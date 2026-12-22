import uuid

from fastapi import APIRouter
from sqlalchemy import or_, select

from app.api.deps import DbSession, OfficerUser, StudentUser
from app.core.errors import Conflict, NotFound
from app.models.skill import Skill, StudentSkill
from app.models.student import StudentProfile
from app.schemas.skill import ClaimSkill, SkillCreate, SkillOut, SkillUpdate, StudentSkillOut
from app.services import audit_service, skill_state_service

router = APIRouter(prefix="/skills", tags=["skills"])


def _visible(tenant_id):
    return or_(Skill.tenant_id.is_(None), Skill.tenant_id == tenant_id)


@router.get("", response_model=list[SkillOut])
def taxonomy(db: DbSession, student: StudentUser):
    return list(db.scalars(select(Skill).where(_visible(student.tenant_id), Skill.is_active.is_(True)).order_by(Skill.category, Skill.name)))


@router.get("/catalog", response_model=list[SkillOut])
def officer_taxonomy(db: DbSession, officer: OfficerUser):
    return list(db.scalars(select(Skill).where(_visible(officer.tenant_id)).order_by(Skill.category, Skill.name)))


@router.post("", response_model=SkillOut, status_code=201)
def create_skill(body: SkillCreate, db: DbSession, officer: OfficerUser):
    if db.scalar(select(Skill.id).where(_visible(officer.tenant_id), Skill.name.ilike(body.name))):
        raise Conflict("A skill with this name already exists")
    skill = Skill(tenant_id=officer.tenant_id, **body.model_dump())
    db.add(skill)
    audit_service.log(db, actor=officer, action="skill.create", entity_type="skill", after=body.model_dump())
    db.commit()
    return skill


@router.patch("/{skill_id}", response_model=SkillOut)
def update_skill(skill_id: uuid.UUID, body: SkillUpdate, db: DbSession, officer: OfficerUser):
    skill = db.get(Skill, skill_id)
    if not skill or skill.tenant_id != officer.tenant_id:  # global skills are read-only for colleges
        raise NotFound("Skill not found or not editable")
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(skill, k, v)
    audit_service.log(db, actor=officer, action="skill.update", entity_type="skill", entity_id=skill.id, after=body.model_dump(exclude_unset=True))
    db.commit()
    return skill


@router.get("/me", response_model=list[StudentSkillOut])
def my_skills(db: DbSession, student: StudentUser):
    rows = db.scalars(select(StudentSkill).where(StudentSkill.student_id == student.id))
    return [skill_state_service.serialize_student_skill(ss) for ss in rows]


@router.post("/me", response_model=StudentSkillOut, status_code=201)
def claim_skill(body: ClaimSkill, db: DbSession, student: StudentUser):
    skill = db.scalar(select(Skill).where(Skill.id == body.skill_id, _visible(student.tenant_id)))
    if not skill:
        raise NotFound("Skill not found")
    ss = skill_state_service.ensure_student_skill(db, tenant_id=student.tenant_id, student_id=student.id, skill_id=skill.id, self_reported=True)
    db.commit()
    return skill_state_service.serialize_student_skill(ss)


@router.get("/me/{student_skill_id}", response_model=StudentSkillOut)
def my_skill_detail(student_skill_id: uuid.UUID, db: DbSession, student: StudentUser):
    ss = db.get(StudentSkill, student_skill_id)
    if not ss or ss.student_id != student.id:
        raise NotFound("Skill record not found")
    return skill_state_service.serialize_student_skill(ss)


@router.get("/students/{student_id}", response_model=list[StudentSkillOut])
def student_skills(student_id: uuid.UUID, db: DbSession, officer: OfficerUser):
    s = db.get(StudentProfile, student_id)
    if not s or s.tenant_id != officer.tenant_id:
        raise NotFound("Student not found")
    rows = db.scalars(select(StudentSkill).where(StudentSkill.student_id == s.id))
    return [skill_state_service.serialize_student_skill(ss) for ss in rows]
