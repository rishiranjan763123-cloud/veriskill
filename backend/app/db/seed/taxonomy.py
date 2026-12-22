from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.skill import Skill

# (name, category, validity_days)
GLOBAL_SKILLS = [
    ("Python", "technical", 365), ("SQL", "technical", 365), ("Java", "technical", 365), ("REST APIs", "technical", 365),
    ("Docker", "technical", 365), ("Git", "technical", 540), ("Cloud deployment", "technical", 365), ("Debugging", "technical", 365),
    ("JavaScript", "technical", 365), ("Problem solving", "aptitude", 365), ("Quantitative aptitude", "aptitude", 365),
    ("Communication", "communication", 365),
]


def seed_skills(db: Session) -> dict[str, Skill]:
    existing = {s.name: s for s in db.scalars(select(Skill).where(Skill.tenant_id.is_(None)))}
    for name, cat, days in GLOBAL_SKILLS:
        if name not in existing:
            s = Skill(tenant_id=None, name=name, category=cat, validity_days=days)
            db.add(s)
            existing[name] = s
    db.flush()
    return existing
