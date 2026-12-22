import uuid
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.permissions import Role
from app.core.security import hash_password
from app.models.assessment import Assessment, Question, QuestionBank
from app.models.company import Company
from app.models.drive import Drive, DriveStatus
from app.models.mock_drive import MockDrive
from app.models.tenant import Tenant
from app.models.user import User
from app.utils.dates import utcnow

DEMO_PASSWORD = "Demo@12345"
UNIVERSITY_ID = uuid.UUID("11111111-1111-1111-1111-111111111111")


def _user(db: Session, **kw) -> User:
    existing = db.scalar(select(User).where(User.email == kw["email"]))
    if existing:
        return existing
    u = User(password_hash=hash_password(DEMO_PASSWORD), status="active", **kw)
    db.add(u)
    db.flush()
    return u


QUESTIONS = {
    "aptitude": [("Problem solving", "If 3 workers finish a job in 12 days, how many days do 4 workers need?", ["8", "9", "10", "16"], "9"),
                 ("Quantitative aptitude", "What is 15% of 240?", ["24", "30", "36", "42"], "36"),
                 ("Problem solving", "Next in series 2, 6, 12, 20, ?", ["28", "30", "32", "36"], "30"),
                 ("Quantitative aptitude", "A train covers 120 km in 2 hours. Speed in km/h?", ["50", "60", "70", "80"], "60")],
    "technical": [("SQL joins", "Which join returns all rows from the left table even without a match?", ["INNER", "LEFT", "CROSS", "SELF"], "LEFT"),
                  ("SQL joins", "A JOIN without an ON condition (cartesian product) is also called?", ["CROSS JOIN", "LEFT JOIN", "FULL JOIN", "SEMI JOIN"], "CROSS JOIN"),
                  ("Python basics", "What does len([1, 2, 3]) return?", ["2", "3", "4", "error"], "3"),
                  ("REST APIs", "Which HTTP status means 'resource created'?", ["200", "201", "204", "301"], "201")],
}


def seed_college(db: Session, skills: dict, roles: dict) -> dict:
    tenant = db.scalar(select(Tenant).where(Tenant.slug == "meridian-institute"))
    if not tenant:
        tenant = Tenant(name="Meridian Institute", slug="meridian-institute", university_id=UNIVERSITY_ID)
        db.add(tenant)
        db.flush()
    officer = _user(db, tenant_id=tenant.id, role=Role.OFFICER, email="officer@meridian.edu", full_name="Neha Sharma")
    recruiter = _user(db, tenant_id=tenant.id, role=Role.RECRUITER, email="recruiter@northstar.com", full_name="Rohan Mehta", company_name="Northstar Systems")
    univ = _user(db, tenant_id=None, university_id=UNIVERSITY_ID, role=Role.UNIVERSITY_ADMIN, email="admin@university.edu", full_name="University Admin")
    _user(db, tenant_id=None, role=Role.SUPER_ADMIN, email="root@veriskill.local", full_name="Platform Admin")

    banks = {}
    for kind, items in QUESTIONS.items():
        bank = QuestionBank(tenant_id=tenant.id, name=f"{kind.title()} bank", type=kind, created_by=officer.id)
        db.add(bank)
        db.flush()
        banks[kind] = bank
        for topic, prompt, options, answer in items:
            db.add(Question(tenant_id=tenant.id, bank_id=bank.id, type=kind, prompt=prompt, options=options, answer=answer, topic=topic,
                            skill_id=skills[topic].id if topic in skills else None, marks=2 if kind == "technical" else 1))
    db.flush()
    aptitude = Assessment(tenant_id=tenant.id, title="Aptitude baseline", type="aptitude", bank_id=banks["aptitude"].id, num_questions=4, duration_minutes=20)
    sql = Assessment(tenant_id=tenant.id, title="SQL assessment", type="technical", bank_id=banks["technical"].id, num_questions=4,
                     duration_minutes=30, skill_id=skills["SQL"].id, pass_percent=60)
    db.add_all([aptitude, sql])
    db.flush()
    interview_bank = QuestionBank(tenant_id=tenant.id, name="Interview questions", type="interview", created_by=officer.id)
    db.add(interview_bank)
    db.flush()
    iq = [Question(tenant_id=tenant.id, bank_id=interview_bank.id, type="interview", prompt=p, topic=t, marks=5, status="approved")
          for p, t in [("Explain how you would index a table used for reporting queries.", "Database design"),
                       ("Walk me through debugging a slow API endpoint.", "Debugging"),
                       ("Describe a project and a trade-off you made.", "Communication")]]
    db.add_all(iq)
    db.flush()
    mock = MockDrive(tenant_id=tenant.id, title="Backend mock drive", role_id=roles["Backend Developer"].id, created_by=officer.id,
                     config={"aptitude_assessment_id": str(aptitude.id), "machine_assessment_id": str(sql.id),
                             "interview_question_ids": [str(q.id) for q in iq]})
    company = Company(tenant_id=tenant.id, name="Northstar Systems", contact_email="hr@northstar.example", website="https://northstar.example")
    db.add_all([mock, company])
    db.flush()
    drive = Drive(tenant_id=tenant.id, company_id=company.id, role_id=roles["Backend Developer"].id, title="Northstar Systems · Backend Engineer",
                  description="Backend engineer role for CSE and IT", drive_date=(utcnow() + timedelta(days=14)).date(),
                  application_deadline=utcnow() + timedelta(days=10), ctc_lpa=8.0, status=DriveStatus.DRAFT, created_by=officer.id)
    history = Drive(tenant_id=tenant.id, company_id=company.id, title="2026 placement season (historical outcomes)",
                    description="Closed drive holding earlier offers for analytics", status=DriveStatus.CLOSED, created_by=officer.id)
    db.add_all([drive, history])
    db.flush()
    return {"history_drive": history, "tenant": tenant, "officer": officer, "recruiter": recruiter, "university_admin": univ, "company": company,
            "drive": drive, "mock_drive": mock, "sql_assessment": sql}
