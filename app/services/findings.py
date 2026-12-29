"""Finding rules: human evidence and programme scope remain mandatory."""

from fastapi import HTTPException

from app.repositories import findings as finding_repository
from app.repositories import evidence as evidence_repository
from app.repositories import programmes as programme_repository
from app.repositories import recon as recon_repository
from app.schemas.findings import FindingCreate, FindingRead, FindingUpdate
from app.services.scope import is_asset_in_scope


def _programme(programme_id: int):
    programme = programme_repository.get_programme(programme_id)
    if programme is None:
        raise HTTPException(404, f"Programme {programme_id} was not found")
    return programme


def _get_or_404(finding_id: int) -> FindingRead:
    finding = finding_repository.get_finding(finding_id)
    if finding is None:
        raise HTTPException(404, f"Finding {finding_id} was not found")
    return finding


def list_findings(programme_id: int | None = None, finding_status: str | None = None, severity: str | None = None, limit: int | None = None, offset: int = 0) -> list[FindingRead]:
    if programme_id is not None:
        _programme(programme_id)
    return finding_repository.list_findings(programme_id, finding_status, severity, limit, offset)


def get_finding(finding_id: int) -> FindingRead:
    return _get_or_404(finding_id)


def create_finding(payload: FindingCreate) -> FindingRead:
    programme = _programme(payload.programme_id)
    if not is_asset_in_scope(payload.asset, programme.allowed_assets, programme.excluded_assets):
        raise HTTPException(422, "Asset is outside the programme's allowed scope or is explicitly excluded")
    if payload.recon_result_id is not None:
        recon = recon_repository.get_result(payload.recon_result_id)
        if recon is None:
            raise HTTPException(404, f"Recon result {payload.recon_result_id} was not found")
        if recon.programme_id != payload.programme_id:
            raise HTTPException(422, "Evidence must belong to the same programme")
    if payload.status in {"accepted", "resolved"}:
        raise HTTPException(422, "Create a finding as a draft or triage record, then validate evidence before accepting it")
    return finding_repository.create_finding(payload)


def update_finding(finding_id: int, payload: FindingUpdate) -> FindingRead:
    current = _get_or_404(finding_id)
    requested_status = payload.status
    if requested_status in {"accepted", "resolved"} and current.status not in {"accepted", "resolved"}:
        validated = evidence_repository.list_evidence(finding_id, "validated")
        if not validated:
            raise HTTPException(409, "At least one evidence item must be validated by a human before accepting or resolving a finding")
    updated = finding_repository.update_finding(finding_id, payload.model_dump(exclude_unset=True))
    if updated is None:
        raise HTTPException(404, f"Finding {finding_id} was not found")
    return updated


def delete_finding(finding_id: int) -> None:
    if not finding_repository.delete_finding(finding_id):
        raise HTTPException(404, f"Finding {finding_id} was not found")
