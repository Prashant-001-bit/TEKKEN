"""Manual/import-only reconnaissance result API routes."""

from fastapi import APIRouter, Query, status

from app.schemas.recon import ReconResultCreate, ReconResultRead, ReconResultType, ReconReviewStatus, ReconResultUpdate
from app.services import recon as recon_service


router = APIRouter(prefix="/recon-results", tags=["Reconnaissance"])


@router.post("", response_model=ReconResultRead, status_code=status.HTTP_201_CREATED)
def create_result(result: ReconResultCreate) -> ReconResultRead:
    return recon_service.create_result(result)


@router.get("", response_model=list[ReconResultRead])
def list_results(programme_id: int | None = Query(default=None, gt=0), review_status: ReconReviewStatus | None = None, result_type: ReconResultType | None = None, limit: int = Query(default=100, ge=1, le=500), offset: int = Query(default=0, ge=0)) -> list[ReconResultRead]:
    return recon_service.list_results(programme_id, review_status, result_type, limit, offset)


@router.get("/{result_id}", response_model=ReconResultRead)
def get_result(result_id: int) -> ReconResultRead:
    return recon_service.get_result(result_id)


@router.patch("/{result_id}", response_model=ReconResultRead)
def update_result(result_id: int, result: ReconResultUpdate) -> ReconResultRead:
    return recon_service.update_result(result_id, result)


@router.delete("/{result_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_result(result_id: int) -> None:
    recon_service.delete_result(result_id)
