from fastapi import APIRouter

from app.api.deps import DbSession, StudentUser
from app.schemas.integration import GithubCallback, IntegrationStatus
from app.services import github_service

router = APIRouter(prefix="/integrations/github", tags=["integrations"])


@router.get("/authorize-url")
def authorize_url(db: DbSession, student: StudentUser):
    return github_service.authorize_url(db, student)


@router.post("/callback", response_model=IntegrationStatus)
def callback(body: GithubCallback, db: DbSession, student: StudentUser):
    github_service.connect(db, student, body.code, body.state)
    db.commit()
    return github_service.status(db, student)


@router.get("/status", response_model=IntegrationStatus)
def status(db: DbSession, student: StudentUser):
    return github_service.status(db, student)


@router.post("/sync")
def sync(db: DbSession, student: StudentUser):
    result = github_service.sync(db, student)
    db.commit()
    return result


@router.delete("", status_code=204)
def disconnect(db: DbSession, student: StudentUser):
    github_service.revoke(db, student)
    db.commit()
