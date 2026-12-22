from fastapi import APIRouter, Request, Response

from app.api.deps import DbSession, OfficerUser, client_ip
from app.schemas.report import ReportFormat, ReportType
from app.services import audit_service, export_service, report_data

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/export")
def export(request: Request, db: DbSession, officer: OfficerUser, type: ReportType = ReportType.COHORT, format: ReportFormat = ReportFormat.XLSX):
    title, sections = report_data.build(db, officer.tenant_id, type.value)
    data, content_type, ext = export_service.render(title, sections, format.value)
    audit_service.log(db, actor=officer, action="report.export", entity_type="report", entity_id=type.value, after={"format": format.value}, ip=client_ip(request))
    db.commit()
    return Response(content=data, media_type=content_type, headers={"Content-Disposition": f'attachment; filename="veriskill-{type.value}.{ext}"'})
