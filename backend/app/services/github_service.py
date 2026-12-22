import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import BadRequest, Forbidden, NotFound
from app.core.security import create_state_token, decode_token, decrypt_secret, encrypt_secret
from app.integrations.github_client import SCOPE, GithubClient
from app.models.evidence import EvidenceType
from app.models.integration import Integration
from app.models.skill import Skill
from app.models.student import StudentProfile
from app.services import audit_service, consent_service, evidence_service, skill_state_service
from app.utils.dates import utcnow
from app.workers.tasks.code_analysis import analyze_tree

LANGUAGE_TO_SKILL = {"Python": "Python", "Java": "Java", "PLpgSQL": "SQL", "TSQL": "SQL", "Dockerfile": "Docker", "JavaScript": "JavaScript"}
MIN_OWN_COMMITS = 5  # protects against copied or forked-only repositories


def authorize_url(db: Session, student: StudentProfile) -> dict:
    if not consent_service.has_consent(db, student.id, "github_import"):
        raise Forbidden("Grant the 'github_import' consent before connecting GitHub")
    state = create_state_token(student.id)
    return {"url": GithubClient.authorize_url(state), "scope": SCOPE, "read_only": True}


def _active(db: Session, student_id: uuid.UUID) -> Integration | None:
    return db.scalar(select(Integration).where(
        Integration.student_id == student_id, Integration.provider == "github", Integration.revoked_at.is_(None)))


def connect(db: Session, student: StudentProfile, code: str, state: str) -> Integration:
    claims = decode_token(state, "oauth_state")
    if claims["sub"] != str(student.id):
        raise Forbidden("OAuth state does not match this student")
    if not consent_service.has_consent(db, student.id, "github_import"):
        raise Forbidden("Consent for GitHub import is not active")
    client = GithubClient()
    token = client.exchange_code(code)
    login = GithubClient(token).get_user()["login"]
    existing = _active(db, student.id)
    if existing:
        existing.revoked_at = utcnow()
    integ = Integration(tenant_id=student.tenant_id, student_id=student.id, provider="github", external_user=login,
                        token_encrypted=encrypt_secret(token), scopes=[SCOPE], connected_at=utcnow())
    db.add(integ)
    audit_service.log(db, actor=student.user, action="github.connect", entity_type="integration", entity_id=integ.id)
    db.flush()
    return integ


def status(db: Session, student: StudentProfile) -> dict:
    integ = _active(db, student.id)
    return {"provider": "github", "connected": bool(integ), "external_user": integ.external_user if integ else None,
            "scopes": integ.scopes if integ else [], "connected_at": integ.connected_at if integ else None,
            "last_synced_at": integ.last_synced_at if integ else None}


def revoke(db: Session, student: StudentProfile) -> None:
    integ = _active(db, student.id)
    if not integ:
        raise NotFound("GitHub is not connected")
    integ.token_encrypted, integ.revoked_at = None, utcnow()  # token is destroyed locally; student should also revoke app access on GitHub
    audit_service.log(db, actor=student.user, action="github.revoke", entity_type="integration", entity_id=integ.id)


def sync(db: Session, student: StudentProfile) -> dict:
    """Reads repository metadata (read-only) and records evidence. Existing evidence is refreshed, not duplicated."""
    integ = _active(db, student.id)
    if not integ or not integ.token_encrypted:
        raise BadRequest("GitHub is not connected")
    if not consent_service.has_consent(db, student.id, "github_import"):
        raise Forbidden("Consent for GitHub import was withdrawn")
    client = GithubClient(decrypt_secret(integ.token_encrypted))
    login = integ.external_user
    skills = {s.name: s for s in db.scalars(select(Skill).where((Skill.tenant_id.is_(None)) | (Skill.tenant_id == student.tenant_id)))}
    per_skill: dict[str, dict] = {}
    for repo in client.list_repos(login):
        if repo.get("fork") or repo.get("archived"):
            continue
        commits = client.own_commit_count(repo["full_name"], login)
        if commits < MIN_OWN_COMMITS:
            continue
        analysis = analyze_tree(client.tree_paths(repo["full_name"], repo.get("default_branch", "main")))
        for lang in client.languages(repo["full_name"]):
            name = LANGUAGE_TO_SKILL.get(lang)
            if name and name in skills:
                bucket = per_skill.setdefault(name, {"repos": [], "commits": 0, "tests": False})
                bucket["repos"].append(repo["full_name"])
                bucket["commits"] += commits
                bucket["tests"] = bucket["tests"] or analysis["has_tests"]
    created = 0
    for name, info in per_skill.items():
        ss = skill_state_service.ensure_student_skill(db, tenant_id=student.tenant_id, student_id=student.id, skill_id=skills[name].id)
        evidence_service.add_evidence(
            db, student_skill=ss, type=EvidenceType.GITHUB, source=f"GitHub · {info['repos'][0]}",
            title=f"{len(info['repos'])} repositories with own commits", artifact_ref=f"https://github.com/{info['repos'][0]}",
            details={"repos": info["repos"], "own_commits": info["commits"], "has_tests": info["tests"]}, actor=student.user)
        created += 1
    integ.last_synced_at = utcnow()
    return {"skills_updated": created, "skills": sorted(per_skill)}
