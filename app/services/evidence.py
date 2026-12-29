"""Evidence validation rules. Validation is explicit and human-controlled."""

from fastapi import HTTPException
import re

from app.repositories import evidence as evidence_repository
from app.repositories import findings as finding_repository
from app.repositories import integrations as integration_repository
from app.schemas.evidence import EvidenceCreate, EvidenceRead, EvidenceUpdate


def _finding(finding_id: int):
    finding = finding_repository.get_finding(finding_id)
    if finding is None:
        raise HTTPException(404, f"Finding {finding_id} was not found")
    return finding


def _get_or_404(evidence_id: int) -> EvidenceRead:
    evidence = evidence_repository.get_evidence(evidence_id)
    if evidence is None:
        raise HTTPException(404, f"Evidence {evidence_id} was not found")
    return evidence


def list_evidence(finding_id: int | None = None, evidence_status: str | None = None) -> list[EvidenceRead]:
    if finding_id is not None:
        _finding(finding_id)
    return evidence_repository.list_evidence(finding_id, evidence_status)


def get_evidence(evidence_id: int) -> EvidenceRead:
    return _get_or_404(evidence_id)


def create_evidence(payload: EvidenceCreate) -> EvidenceRead:
    _finding(payload.finding_id)
    return evidence_repository.create_evidence(payload)


def update_evidence(evidence_id: int, payload: EvidenceUpdate) -> EvidenceRead:
    _get_or_404(evidence_id)
    updated = evidence_repository.update_evidence(evidence_id, payload.model_dump(exclude_unset=True))
    if updated is None:
        raise HTTPException(404, f"Evidence {evidence_id} was not found")
    return updated


def delete_evidence(evidence_id: int) -> None:
    if not evidence_repository.delete_evidence(evidence_id):
        raise HTTPException(404, f"Evidence {evidence_id} was not found")


def promote_candidate_evidence(finding_id: int) -> EvidenceRead:
    """Turn an analysis candidate's stored capture excerpt into reviewable evidence."""

    finding = _finding(finding_id)
    match = re.match(r"^Imported Burp capture #(\d+)\.", finding.evidence)
    if match is None:
        raise HTTPException(422, "This finding is not an imported-capture analysis candidate")
    capture = integration_repository.get_burp_capture(int(match.group(1)))
    if capture is None:
        raise HTTPException(404, "The source Burp capture for this candidate was not found")
    if capture.programme_id != finding.programme_id or capture.asset.casefold() != finding.asset.casefold():
        raise HTTPException(422, "Candidate evidence does not belong to the finding programme and asset")
    source = f"Burp capture #{capture.id} analysis"
    existing = [item for item in evidence_repository.list_evidence(finding_id) if item.source == source]
    if existing:
        return existing[0]
    return evidence_repository.create_evidence(EvidenceCreate(
        finding_id=finding.id,
        kind="response",
        title="Imported capture analysis evidence",
        content=finding.evidence,
        source=source,
    ))
