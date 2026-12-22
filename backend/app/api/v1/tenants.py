import uuid

from fastapi import APIRouter, Depends, Request
from sqlalchemy import select

from app.api.deps import DbSession, client_ip, require_roles
from app.core.errors import Conflict, NotFound
from app.core.permissions import Role
from app.core.security import hash_password
from app.models.tenant import Tenant
from app.models.user import User
from app.schemas.tenant import TenantCreate, TenantOut, TenantUpdate
from app.services import audit_service

router = APIRouter(prefix="/tenants", tags=["tenants"], dependencies=[Depends(require_roles(Role.SUPER_ADMIN))])


@router.post("", response_model=TenantOut, status_code=201)
def create_tenant(body: TenantCreate, request: Request, db: DbSession, admin: User = Depends(require_roles(Role.SUPER_ADMIN))):
    if db.scalar(select(Tenant.id).where(Tenant.slug == body.slug)):
        raise Conflict("Slug already in use")
    if db.scalar(select(User.id).where(User.email == body.officer_email.lower())):
        raise Conflict("Officer email already registered")
    tenant = Tenant(name=body.name, slug=body.slug, university_id=body.university_id)
    db.add(tenant)
    db.flush()
    db.add(User(tenant_id=tenant.id, university_id=body.university_id, role=Role.OFFICER, email=body.officer_email.lower(),
                full_name=body.officer_name, password_hash=hash_password(body.officer_password)))
    audit_service.log(db, actor=admin, action="tenant.create", entity_type="tenant", entity_id=tenant.id, tenant_id=tenant.id, ip=client_ip(request))
    db.commit()
    return tenant


@router.get("", response_model=list[TenantOut])
def list_tenants(db: DbSession):
    return list(db.scalars(select(Tenant).order_by(Tenant.name)))


@router.get("/{tenant_id}", response_model=TenantOut)
def get_tenant(tenant_id: uuid.UUID, db: DbSession):
    tenant = db.get(Tenant, tenant_id)
    if not tenant:
        raise NotFound("Tenant not found")
    return tenant


@router.patch("/{tenant_id}", response_model=TenantOut)
def update_tenant(tenant_id: uuid.UUID, body: TenantUpdate, db: DbSession, admin: User = Depends(require_roles(Role.SUPER_ADMIN))):
    tenant = db.get(Tenant, tenant_id)
    if not tenant:
        raise NotFound("Tenant not found")
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(tenant, k, v)
    audit_service.log(db, actor=admin, action="tenant.update", entity_type="tenant", entity_id=tenant.id, tenant_id=tenant.id,
                      after=body.model_dump(exclude_unset=True))
    db.commit()
    return tenant
