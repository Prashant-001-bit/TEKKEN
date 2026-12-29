from fastapi import APIRouter, Query, status

from app.schemas.integrations import BurpCaptureCreate, BurpCaptureRead
from app.services import integrations as integration_service

router = APIRouter(prefix="/integrations", tags=["Integrations"])


@router.post("/burp/captures", response_model=BurpCaptureRead, status_code=status.HTTP_201_CREATED)
def import_burp_capture(capture: BurpCaptureCreate) -> BurpCaptureRead:
    return integration_service.import_burp_capture(capture)


@router.get("/burp/captures", response_model=list[BurpCaptureRead])
def list_burp_captures(programme_id: int | None = Query(default=None, gt=0), limit: int = Query(default=100, ge=1, le=500), offset: int = Query(default=0, ge=0)) -> list[BurpCaptureRead]:
    return integration_service.list_burp_captures(programme_id, limit, offset)
