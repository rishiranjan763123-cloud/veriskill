from sqlalchemy.orm import Session

from app.core.tenancy import bind_tenant
from app.db.seed.demo_college import seed_college
from app.db.seed.demo_students import seed_students
from app.db.seed.roles import seed_roles
from app.db.seed.taxonomy import seed_skills


def run_all(db: Session, students: int = 60) -> dict:
    """Seeds the demo data set. Numbers approximate the sample data used in the product mock-ups
    (1,248 students, ~1,100 opted in, ~68% placed) when run with --students 1248."""
    bind_tenant(db, None, bypass=True)
    skills = seed_skills(db)
    roles = seed_roles(db, skills)
    college = seed_college(db, skills, roles)
    opted = int(students * 1100 / 1248)
    stats = seed_students(db, college["tenant"].id, skills, college["history_drive"], n=students, opted_in=opted, placed=int(opted * 0.68))
    db.commit()
    return {"tenant": college["tenant"].name, **{k: v for k, v in stats.items() if isinstance(v, int)}}
