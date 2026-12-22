import os

os.environ.setdefault("BCRYPT_ROUNDS", "4")  # fast hashing in tests

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.permissions import Role
from app.core.rate_limit import reset_rate_limits
from app.core.security import create_access_token, hash_password
from app.db.base import Base, import_all_models
from app.db.seed import run_all
from app.db.session import get_db
from app.main import app
from app.models.drive import Drive
from app.models.mock_drive import MockDrive
from app.models.role_requirement import JobRole
from app.models.student import StudentProfile
from app.models.tenant import Tenant
from app.models.user import User
from app.services import student_import_service


@pytest.fixture()
def Session():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    import_all_models()
    Base.metadata.create_all(engine)
    yield sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    engine.dispose()


@pytest.fixture()
def db(Session):
    s = Session()
    yield s
    s.close()


@pytest.fixture()
def client(Session):
    def override():
        s = Session()
        try:
            yield s
        finally:
            s.close()

    app.dependency_overrides[get_db] = override
    reset_rate_limits()
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def auth(user: User) -> dict:
    return {"Authorization": f"Bearer {create_access_token(user.id, user.role, user.tenant_id)}"}


@pytest.fixture()
def world(db):
    """Meridian Institute (seeded demo) plus a second college, Coastal College, to prove isolation."""
    run_all(db, students=40)
    get = lambda model, **kw: db.scalar(select(model).filter_by(**kw))
    meridian = get(Tenant, slug="meridian-institute")
    coastal = Tenant(name="Coastal College", slug="coastal-college", university_id=meridian.university_id)
    db.add(coastal)
    db.flush()
    coastal_officer = User(tenant_id=coastal.id, role=Role.OFFICER, email="officer@coastal.edu", full_name="Coastal Officer",
                           password_hash=hash_password("Demo@12345"), status="active")
    db.add(coastal_officer)
    coastal_student = student_import_service.create_student(
        db, coastal.id, {"email": "c.student@coastal.edu", "full_name": "Chitra Nair", "roll_no": "C-001", "branch": "CSE", "batch": 2026,
                         "program": "B.Tech", "cgpa": 8.0, "backlogs": 0, "gender": "Female", "category": "General", "phone": None}, invite=False)
    db.commit()
    rahul = get(StudentProfile, roll_no="CSE2026-001", tenant_id=meridian.id)
    ananya = get(StudentProfile, roll_no="IT2026-002", tenant_id=meridian.id)
    return {
        "meridian": meridian, "coastal": coastal, "coastal_officer": coastal_officer, "coastal_student": coastal_student,
        "officer": get(User, email="officer@meridian.edu"), "recruiter": get(User, email="recruiter@northstar.com"),
        "univ": get(User, email="admin@university.edu"), "rahul": rahul, "ananya": ananya,
        "drive": get(Drive, tenant_id=meridian.id, status="draft"), "mock_drive": get(MockDrive, tenant_id=meridian.id),
        "backend_role": get(JobRole, name="Backend Developer"),
        "h": lambda user: auth(user),
    }
