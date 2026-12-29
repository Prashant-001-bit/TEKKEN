"""Severity assessment API routes."""

from fastapi import APIRouter, Query, status

from app.schemas.severity import SeverityAssessmentCreate, SeverityAssessmentDecision, SeverityAssessmentRead
from app.services import severity as severity_service

router = APIRouter(prefix="/severity-assessments", tags=["Severity"])


@router.post("", response_model=SeverityAssessmentRead, status_code=status.HTTP_201_CREATED)
def create_assessment(assessment: SeverityAssessmentCreate) -> SeverityAssessmentRead:
    return severity_service.create_assessment(assessment)


@router.get("", response_model=list[SeverityAssessmentRead])
def list_assessments(finding_id: int | None = Query(default=None, gt=0)) -> list[SeverityAssessmentRead]:
    return severity_service.list_assessments(finding_id)


@router.post("/{assessment_id}/decision", response_model=SeverityAssessmentRead)
def decide_assessment(assessment_id: int, decision: SeverityAssessmentDecision) -> SeverityAssessmentRead:
    return severity_service.decide_assessment(assessment_id, decision)
