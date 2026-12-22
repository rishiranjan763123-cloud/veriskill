import uuid

from fastapi import APIRouter, Request
from sqlalchemy import select

from app.ai.interview_questions import generate_interview_questions
from app.api.deps import DbSession, OfficerUser, StudentUser, client_ip
from app.core.errors import NotFound
from app.models.mock_drive import MockDrive, MockReport
from app.models.student import StudentProfile
from app.schemas.mock_drive import (
    InterviewGenerate,
    InterviewScore,
    MockDriveCreate,
    MockDriveOut,
    MockReportSummary,
    RoundSubmit,
)
from app.services import mock_drive_service, report_card_service

router = APIRouter(prefix="/mock-drives", tags=["mock-drives"])


# ---- officer: configuration and review ----
@router.post("", response_model=MockDriveOut, status_code=201)
def create_mock_drive(body: MockDriveCreate, db: DbSession, officer: OfficerUser):
    cfg = {"aptitude_assessment_id": str(body.aptitude_assessment_id), "machine_assessment_id": str(body.machine_assessment_id),
           "interview_question_ids": [str(i) for i in body.interview_question_ids]}
    drive = MockDrive(tenant_id=officer.tenant_id, title=body.title, role_id=body.role_id, config=cfg, created_by=officer.id)
    db.add(drive)
    db.commit()
    return drive


@router.get("", response_model=list[MockDriveOut])
def list_mock_drives_officer(db: DbSession, officer: OfficerUser):
    return list(db.scalars(select(MockDrive).where(MockDrive.tenant_id == officer.tenant_id).order_by(MockDrive.created_at.desc())))


@router.get("/available", response_model=list[MockDriveOut])
def list_mock_drives_student(db: DbSession, student: StudentUser):
    return list(db.scalars(select(MockDrive).where(MockDrive.tenant_id == student.tenant_id, MockDrive.status == "active")))


@router.post("/{drive_id}/interview-questions/generate")
def generate_questions(drive_id: uuid.UUID, body: InterviewGenerate, db: DbSession, officer: OfficerUser):
    """AI-assisted. Questions arrive as 'pending_review'; approve them under /assessments/questions/{id}/review."""
    if not _drive(db, drive_id, officer.tenant_id):
        raise NotFound("Mock drive not found")
    qs = generate_interview_questions(db, tenant_id=officer.tenant_id, role=body.role_name, skills=body.skills, count=body.count, actor_id=officer.id)
    db.commit()
    return {"created": [{"id": q.id, "prompt": q.prompt, "topic": q.topic, "status": q.status, "source": q.source} for q in qs]}


@router.get("/reports", response_model=list[MockReportSummary])
def officer_reports(db: DbSession, officer: OfficerUser, student_id: uuid.UUID | None = None):
    stmt = select(MockReport).where(MockReport.tenant_id == officer.tenant_id).order_by(MockReport.created_at.desc()).limit(200)
    if student_id:
        stmt = stmt.where(MockReport.student_id == student_id)
    return list(db.scalars(stmt))


@router.get("/reports/{report_id}/officer")
def officer_report(report_id: uuid.UUID, db: DbSession, officer: OfficerUser):
    report = db.get(MockReport, report_id)
    if not report or report.tenant_id != officer.tenant_id:
        raise NotFound("Report not found")
    return report_card_service.build_report(db, report)


@router.post("/reports/{report_id}/interview-score")
def score_interview(report_id: uuid.UUID, body: InterviewScore, request: Request, db: DbSession, officer: OfficerUser):
    report = db.get(MockReport, report_id)
    if not report or report.tenant_id != officer.tenant_id:
        raise NotFound("Report not found")
    mock_drive_service.score_interview(db, report, body.rubric, officer, body.note, client_ip(request))
    db.commit()
    return report_card_service.build_report(db, report)


# ---- student ----
@router.get("/reports/me", response_model=list[MockReportSummary])
def my_reports(db: DbSession, student: StudentUser):
    return mock_drive_service.retake_history(db, student.id)


@router.get("/reports/{report_id}")
def my_report(report_id: uuid.UUID, db: DbSession, student: StudentUser):
    return report_card_service.build_report(db, _my_report(db, student, report_id))


@router.post("/{drive_id}/start")
def start_run(drive_id: uuid.UUID, db: DbSession, student: StudentUser):
    drive = _drive(db, drive_id, student.tenant_id)
    if not drive:
        raise NotFound("Mock drive not found")
    report = mock_drive_service.start_report(db, student, drive)
    db.commit()
    return {"report_id": report.id, "retake_no": report.retake_no, "status": report.status}


@router.post("/reports/{report_id}/rounds/{round_no}/start")
def start_round(report_id: uuid.UUID, round_no: int, db: DbSession, student: StudentUser):
    report = _my_report(db, student, report_id)
    data = mock_drive_service.start_round(db, report, round_no, student)
    db.commit()
    return data


@router.post("/reports/{report_id}/rounds/{round_no}/submit")
def submit_round(report_id: uuid.UUID, round_no: int, body: RoundSubmit, db: DbSession, student: StudentUser):
    report = _my_report(db, student, report_id)
    rnd = mock_drive_service.submit_round(db, report, round_no, body.answers, student)
    db.commit()
    return {"round_no": rnd.round_no, "status": rnd.status, "score": rnd.score, "max_score": rnd.max_score, "report_status": report.status}


def _drive(db, drive_id: uuid.UUID, tenant_id) -> MockDrive | None:
    d = db.get(MockDrive, drive_id)
    return d if d and d.tenant_id == tenant_id else None


def _my_report(db, student: StudentProfile, report_id: uuid.UUID) -> MockReport:
    r = db.get(MockReport, report_id)
    if not r or r.student_id != student.id:
        raise NotFound("Report not found")
    return r
