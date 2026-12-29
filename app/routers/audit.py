from fastapi import APIRouter, Query

from app.repositories.audit import list_events
from app.schemas.audit import AuditEventRead

router = APIRouter(prefix="/audit", tags=["Audit"])


@router.get("", response_model=list[AuditEventRead])
def get_audit_events(limit: int = Query(default=100, ge=1, le=500)) -> list[AuditEventRead]:
    return list_events(limit)
