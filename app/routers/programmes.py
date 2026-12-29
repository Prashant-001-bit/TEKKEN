"""Programme scope API routes."""

from fastapi import APIRouter, Query, status

from app.schemas.programmes import (
    ProgrammeCreate,
    ProgrammeMutationResponse,
    ProgrammeRead,
    ProgrammeStatus,
    ProgrammeUpdate,
)
from app.services import programmes as programme_service


router = APIRouter(prefix="/programmes", tags=["Programmes"])


@router.post("", response_model=ProgrammeMutationResponse, status_code=status.HTTP_201_CREATED)
def create_programme(programme: ProgrammeCreate) -> ProgrammeMutationResponse:
    created = programme_service.create_programme(programme)
    return ProgrammeMutationResponse(
        message="Programme saved successfully", **created.model_dump()
    )


@router.get("", response_model=list[ProgrammeRead])
def get_programmes(
    search: str | None = Query(default=None, max_length=120),
    programme_status: ProgrammeStatus | None = Query(default=None, alias="status"),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[ProgrammeRead]:
    return programme_service.list_programmes(search=search, programme_status=programme_status, limit=limit, offset=offset)


@router.get("/{programme_id}", response_model=ProgrammeRead)
def get_programme(programme_id: int) -> ProgrammeRead:
    return programme_service.get_programme(programme_id)


@router.patch("/{programme_id}", response_model=ProgrammeMutationResponse)
@router.put("/{programme_id}", response_model=ProgrammeMutationResponse)
def update_programme(
    programme_id: int, programme: ProgrammeUpdate
) -> ProgrammeMutationResponse:
    updated = programme_service.update_programme(programme_id, programme)
    return ProgrammeMutationResponse(
        message="Programme updated successfully", **updated.model_dump()
    )


@router.delete("/{programme_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_programme(programme_id: int) -> None:
    programme_service.delete_programme(programme_id)
