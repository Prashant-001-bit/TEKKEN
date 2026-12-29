"""Human-reviewed vulnerability finding API routes."""

from fastapi import APIRouter, Query, status

from app.schemas.evidence import EvidenceRead
from app.schemas.findings import FindingCreate, FindingRead, FindingSeverity, FindingStatus, FindingUpdate
from app.services import findings as finding_service
from app.services import evidence as evidence_service

router = APIRouter(prefix="/findings", tags=["Findings"])


@router.post("", response_model=FindingRead, status_code=status.HTTP_201_CREATED)
def create_finding(finding: FindingCreate) -> FindingRead:
    return finding_service.create_finding(finding)


@router.get("", response_model=list[FindingRead])
def list_findings(programme_id: int | None = Query(default=None, gt=0), finding_status: FindingStatus | None = Query(default=None, alias="status"), severity: FindingSeverity | None = None, limit: int = Query(default=100, ge=1, le=500), offset: int = Query(default=0, ge=0)) -> list[FindingRead]:
    return finding_service.list_findings(programme_id, finding_status, severity, limit, offset)


@router.get("/{finding_id}", response_model=FindingRead)
def get_finding(finding_id: int) -> FindingRead:
    return finding_service.get_finding(finding_id)


@router.patch("/{finding_id}", response_model=FindingRead)
def update_finding(finding_id: int, finding: FindingUpdate) -> FindingRead:
    return finding_service.update_finding(finding_id, finding)


@router.post("/{finding_id}/promote-candidate-evidence", response_model=EvidenceRead)
def promote_candidate_evidence(finding_id: int) -> EvidenceRead:
    return evidence_service.promote_candidate_evidence(finding_id)


@router.delete("/{finding_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_finding(finding_id: int) -> None:
    finding_service.delete_finding(finding_id)
