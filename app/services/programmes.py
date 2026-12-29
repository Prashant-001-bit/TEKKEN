"""Programme business rules."""

from fastapi import HTTPException, status

from app.repositories import programmes as programme_repository
from app.schemas.programmes import ProgrammeCreate, ProgrammeRead, ProgrammeUpdate


def _raise_not_found(programme_id: int) -> None:
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"Programme {programme_id} was not found",
    )


def list_programmes(search: str | None = None, programme_status: str | None = None, limit: int | None = None, offset: int = 0) -> list[ProgrammeRead]:
    return programme_repository.list_programmes(search=search, status=programme_status, limit=limit, offset=offset)


def get_programme(programme_id: int) -> ProgrammeRead:
    programme = programme_repository.get_programme(programme_id)
    if programme is None:
        _raise_not_found(programme_id)
    return programme


def create_programme(payload: ProgrammeCreate) -> ProgrammeRead:
    return programme_repository.create_programme(payload)


def update_programme(programme_id: int, payload: ProgrammeUpdate) -> ProgrammeRead:
    current = get_programme(programme_id)
    editable_fields = {
        "name",
        "platform",
        "allowed_assets",
        "excluded_assets",
        "automation_rules",
        "notes",
        "status",
    }
    merged = current.model_dump(include=editable_fields)
    merged.update(payload.model_dump(exclude_unset=True))
    validated = ProgrammeCreate.model_validate(merged)
    updated = programme_repository.update_programme(
        programme_id, validated.model_dump(exclude={"id", "created_at", "updated_at"})
    )
    if updated is None:
        _raise_not_found(programme_id)
    return updated


def delete_programme(programme_id: int) -> None:
    if not programme_repository.delete_programme(programme_id):
        _raise_not_found(programme_id)
