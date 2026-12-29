"""Human-controlled reconnaissance result service."""

from fastapi import HTTPException, status

from app.repositories import programmes as programme_repository
from app.repositories import recon as recon_repository
from app.schemas.recon import ReconResultCreate, ReconResultRead, ReconResultUpdate
from app.services.scope import is_asset_in_scope


def _not_found(result_id: int) -> None:
    raise HTTPException(status_code=404, detail=f"Recon result {result_id} was not found")


def _programme_scope(programme_id: int) -> tuple[list[str], list[str]]:
    programme = programme_repository.get_programme(programme_id)
    if programme is None:
        raise HTTPException(status_code=404, detail=f"Programme {programme_id} was not found")
    return programme.allowed_assets, programme.excluded_assets


def _enforce_scope(programme_id: int, asset: str) -> None:
    allowed, excluded = _programme_scope(programme_id)
    if not is_asset_in_scope(asset, allowed, excluded):
        raise HTTPException(status_code=422, detail="Asset is outside the programme's allowed scope or is explicitly excluded")


def list_results(programme_id: int | None = None, review_status: str | None = None, result_type: str | None = None, limit: int | None = None, offset: int = 0) -> list[ReconResultRead]:
    if programme_id is not None:
        _programme_scope(programme_id)
    return recon_repository.list_results(programme_id, review_status, result_type, limit, offset)


def get_result(result_id: int) -> ReconResultRead:
    result = recon_repository.get_result(result_id)
    if result is None:
        _not_found(result_id)
    return result


def create_result(payload: ReconResultCreate) -> ReconResultRead:
    _enforce_scope(payload.programme_id, payload.asset)
    return recon_repository.create_result(payload)


def update_result(result_id: int, payload: ReconResultUpdate) -> ReconResultRead:
    get_result(result_id)
    updated = recon_repository.update_result(result_id, payload.model_dump(exclude_unset=True))
    if updated is None:
        _not_found(result_id)
    return updated


def delete_result(result_id: int) -> None:
    if not recon_repository.delete_result(result_id):
        _not_found(result_id)
