from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.role_requirement import JobRole, RoleRequirement
from app.models.skill import Skill

# role -> [(skill, importance 1-3)]. Importance is shown openly to students and recruiters.
ROLES = {
    "Backend Developer": [("Python", 3), ("REST APIs", 3), ("SQL", 3), ("Debugging", 2), ("Communication", 2)],
    "Full Stack Developer": [("JavaScript", 3), ("REST APIs", 2), ("SQL", 2), ("Git", 2), ("Communication", 2)],
    "Data Analyst": [("SQL", 3), ("Python", 2), ("Problem solving", 2), ("Communication", 2)],
}


def seed_roles(db: Session, skills: dict[str, Skill]) -> dict[str, JobRole]:
    out = {r.name: r for r in db.scalars(select(JobRole).where(JobRole.tenant_id.is_(None)))}
    for name, reqs in ROLES.items():
        if name in out:
            continue
        role = JobRole(tenant_id=None, name=name, description=f"Entry-level {name.lower()} role")
        db.add(role)
        db.flush()
        for skill_name, importance in reqs:
            db.add(RoleRequirement(tenant_id=None, role_id=role.id, skill_id=skills[skill_name].id, importance=importance))
        out[name] = role
    db.flush()
    for r in out.values():
        db.refresh(r, attribute_names=["requirements"])
    return out
