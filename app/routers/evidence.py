"""Evidence intake and human validation API routes."""

from fastapi import APIRouter, Query, status

from app.schemas.evidence import EvidenceCreate, EvidenceRead, EvidenceStatus, EvidenceUpdate
from app.services import evidence as evidence_service

router = APIRouter(prefix="/evidence", tags=["Evidence"])


@router.post("", response_model=EvidenceRead, status_code=status.HTTP_201_CREATED)
def create_evidence(evidence: EvidenceCreate) -> EvidenceRead:
    return evidence_service.create_evidence(evidence)


@router.get("", response_model=list[EvidenceRead])
def list_evidence(finding_id: int | None = Query(default=None, gt=0), evidence_status: EvidenceStatus | None = Query(default=None, alias="status")) -> list[EvidenceRead]:
    return evidence_service.list_evidence(finding_id, evidence_status)


@router.get("/{evidence_id}", response_model=EvidenceRead)
def get_evidence(evidence_id: int) -> EvidenceRead:
    return evidence_service.get_evidence(evidence_id)


@router.patch("/{evidence_id}", response_model=EvidenceRead)
def update_evidence(evidence_id: int, evidence: EvidenceUpdate) -> EvidenceRead:
    return evidence_service.update_evidence(evidence_id, evidence)


@router.delete("/{evidence_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_evidence(evidence_id: int) -> None:
    evidence_service.delete_evidence(evidence_id)
