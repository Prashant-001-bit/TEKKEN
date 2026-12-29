from fastapi import APIRouter, Query, status

from app.schemas.scanning import ScanJobCreate, ScanJobRead
from app.services import scanning as scan_service

router = APIRouter(prefix="/scan-jobs", tags=["Approved scanning"])


@router.post("", response_model=ScanJobRead, status_code=status.HTTP_201_CREATED)
def create_job(job: ScanJobCreate) -> ScanJobRead:
    return scan_service.create_job(job)


@router.get("", response_model=list[ScanJobRead])
def list_jobs(programme_id: int | None = Query(default=None, gt=0)) -> list[ScanJobRead]:
    return scan_service.list_jobs(programme_id)


@router.post("/{job_id}/approve", response_model=ScanJobRead)
def approve_job(job_id: int) -> ScanJobRead:
    return scan_service.approve_job(job_id)


@router.post("/{job_id}/run", response_model=ScanJobRead)
def run_job(job_id: int) -> ScanJobRead:
    return scan_service.run_job(job_id)
