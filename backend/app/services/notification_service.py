from sqlalchemy import select
from sqlalchemy.orm import Session

from app.integrations.email_provider import send_email
from app.models.appeal import Appeal
from app.models.application import Application
from app.models.drive import Drive
from app.models.student import StudentProfile
from app.services import eligibility_service


def _mail(student: StudentProfile, subject: str, body: str) -> None:
    send_email(student.user.email, subject, f"<p>Hi {student.user.full_name},</p><p>{body}</p><p>- Veriskill</p>")


def notify_status_change(db: Session, application: Application) -> None:
    student, drive = db.get(StudentProfile, application.student_id), db.get(Drive, application.drive_id)
    if student and drive:
        _mail(student, f"Application update: {drive.title}", f"Your application for {drive.title} is now <b>{application.stage}</b>.")


def notify_appeal_decision(db: Session, appeal: Appeal) -> None:
    student = db.get(StudentProfile, appeal.student_id)
    if student:
        _mail(student, "Your appeal was reviewed", f"Your appeal was <b>{appeal.status}</b>. Officer note: {appeal.decision_note or '-'}")


def remind_unapplied(db: Session, drive: Drive) -> int:
    applied = set(db.scalars(select(Application.student_id).where(Application.drive_id == drive.id)))
    sent = 0
    for s in db.scalars(select(StudentProfile).where(StudentProfile.tenant_id == drive.tenant_id, StudentProfile.placement_opted_in.is_(True))):
        if s.id not in applied and eligibility_service.is_eligible(db, drive, s):
            _mail(s, f"Deadline soon: {drive.title}", f"Applications for {drive.title} close within 24 hours.")
            sent += 1
    return sent
