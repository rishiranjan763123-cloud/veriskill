import random
from datetime import timedelta

from sqlalchemy.orm import Session

from app.core.permissions import Role
from app.core.security import hash_password
from app.models.application import Application, Stage
from app.models.consent import Consent
from app.models.evidence import Evidence, EvidenceStatus
from app.models.skill import SkillState, StudentSkill
from app.models.student import StudentProfile
from app.models.user import User
from app.services import skill_state_service
from app.utils.dates import utcnow

BRANCHES = ["CSE", "CSE", "CSE", "IT", "IT", "ECE", "ME"]
CORE_SKILLS = ["Python", "SQL", "REST APIs", "Debugging", "Communication", "Problem solving", "Git", "Docker", "Java"]
FIRST = ["Aarav", "Diya", "Vivaan", "Isha", "Kabir", "Meera", "Arjun", "Saanvi", "Rohit", "Priya", "Karan", "Sneha", "Yash", "Tara", "Dev"]
LAST = ["Patel", "Shah", "Singh", "Gupta", "Nair", "Reddy", "Joshi", "Mehta", "Verma", "Iyer", "Das", "Khan"]


def _add_student(db, tenant_id, pw_hash, *, email, name, roll, branch, batch, cgpa, backlogs, gender, category, opted, shared) -> StudentProfile:
    user = User(tenant_id=tenant_id, role=Role.STUDENT, email=email, full_name=name, password_hash=pw_hash, status="active")
    db.add(user)
    db.flush()
    s = StudentProfile(tenant_id=tenant_id, user_id=user.id, roll_no=roll, branch=branch, batch=batch, cgpa=cgpa, backlogs=backlogs,
                       gender=gender, category=category, placement_opted_in=opted, shared_with_recruiters=shared)
    db.add(s)
    db.flush()
    now = utcnow()
    db.add(Consent(tenant_id=tenant_id, student_id=s.id, scope="data_processing", granted=True, granted_at=now))
    if shared:
        db.add(Consent(tenant_id=tenant_id, student_id=s.id, scope="recruiter_share", granted=True, granted_at=now))
    return s


def _give_skill(db, tenant_id, student, skill, state: str, days_ago: int, source: str, score: float | None = None):
    """Creates the skill record and, unless it is merely claimed, one accepted evidence item; the state is then computed."""
    ss = StudentSkill(tenant_id=tenant_id, student_id=student.id, skill_id=skill.id, self_reported=state == SkillState.CLAIMED)
    db.add(ss)
    if state != SkillState.CLAIMED:
        verified = utcnow() - timedelta(days=days_ago)
        ev = Evidence(tenant_id=tenant_id, student_id=student.id, type="github" if "GitHub" in source else "assessment",
                      source=source, title=source, score=score, max_score=100 if score else None, status=EvidenceStatus.ACCEPTED,
                      verified_at=verified, expires_at=verified + timedelta(days=skill.validity_days))
        ss.evidence.append(ev)
    db.flush()
    skill_state_service.recompute(db, ss)
    return ss


def seed_students(db: Session, tenant_id, skills: dict, drive, n: int = 60, opted_in: int | None = None, placed: int | None = None, seed: int = 7) -> dict:
    rng = random.Random(seed)
    pw = hash_password("Demo@12345")
    opted_in = opted_in if opted_in is not None else int(n * 0.88)
    placed = placed if placed is not None else int(opted_in * 0.68)

    rahul = _add_student(db, tenant_id, pw, email="rahul.kumar@meridian.edu", name="Rahul Kumar", roll="CSE2026-001", branch="CSE", batch=2026,
                         cgpa=8.1, backlogs=0, gender="Male", category="General", opted=True, shared=True)
    ananya = _add_student(db, tenant_id, pw, email="ananya.m@meridian.edu", name="Ananya Menon", roll="IT2026-002", branch="IT", batch=2026,
                          cgpa=8.4, backlogs=0, gender="Female", category="OBC", opted=True, shared=True)
    # Rahul: Python verified (GitHub 12 days ago), SQL verified (assessment 82%, 3 months ago), Cloud claimed, Java refresh due
    _give_skill(db, tenant_id, rahul, skills["Python"], SkillState.VERIFIED, 12, "GitHub · campus-api repository")
    _give_skill(db, tenant_id, rahul, skills["SQL"], SkillState.VERIFIED, 90, "Assessment · SQL assessment", 82)
    _give_skill(db, tenant_id, rahul, skills["Cloud deployment"], SkillState.CLAIMED, 0, "Self-reported")
    _give_skill(db, tenant_id, rahul, skills["Java"], SkillState.VERIFIED, 425, "Lab project · Java")  # 14 months old: Refresh due
    _give_skill(db, tenant_id, ananya, skills["Python"], SkillState.VERIFIED, 30, "GitHub · capstone project")
    _give_skill(db, tenant_id, ananya, skills["Communication"], SkillState.VERIFIED, 20, "Mock interview report", 78)
    _give_skill(db, tenant_id, ananya, skills["SQL"], SkillState.CLAIMED, 0, "Self-reported")

    students = [rahul, ananya]
    for i in range(3, n + 1):
        branch = rng.choice(BRANCHES)
        s = _add_student(db, tenant_id, pw, email=f"student{i}@meridian.edu", name=f"{rng.choice(FIRST)} {rng.choice(LAST)}",
                         roll=f"{branch}2026-{i:03d}", branch=branch, batch=2026, cgpa=round(rng.uniform(5.8, 9.4), 1),
                         backlogs=rng.choice([0, 0, 0, 0, 1, 2]), gender=rng.choice(["Male", "Female", "Female", "Male", "Other"]),
                         category=rng.choice(["General", "OBC", "SC", "ST", "EWS"]), opted=i <= opted_in + 2, shared=rng.random() < 0.5)
        for name in rng.sample(CORE_SKILLS, rng.randint(3, 6)):
            roll = rng.random()
            state = SkillState.VERIFIED if roll < 0.55 else SkillState.EXPIRED if roll < 0.7 else SkillState.CLAIMED
            age = rng.randint(5, 200) if state == SkillState.VERIFIED else rng.randint(400, 700)
            _give_skill(db, tenant_id, s, skills[name], SkillState.VERIFIED if state != SkillState.CLAIMED else state, age, "Assessment · baseline", rng.randint(55, 95))
        students.append(s)

    opted_students = [s for s in students if s.placement_opted_in]
    now = utcnow()
    for idx, s in enumerate(rng.sample(opted_students, min(placed, len(opted_students)))):
        stage = rng.choice([Stage.OFFERED, Stage.JOINED])
        app = Application(tenant_id=tenant_id, drive_id=drive.id, student_id=s.id, stage=stage, offer_ctc_lpa=round(rng.uniform(3.5, 14), 1))
        app.updated_at = now - timedelta(days=rng.randint(0, 20) if idx % 2 == 0 else rng.randint(40, 120))
        db.add(app)
    db.flush()
    return {"students": len(students), "opted_in": len(opted_students), "placed": min(placed, len(opted_students)), "rahul": rahul, "ananya": ananya}
