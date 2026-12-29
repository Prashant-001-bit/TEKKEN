"""Explainable severity suggestions with explicit human approval."""

from fastapi import HTTPException

from app.repositories import findings as finding_repository
from app.repositories import severity as severity_repository
from app.schemas.severity import SeverityAssessmentCreate, SeverityAssessmentDecision, SeverityAssessmentRead


LEVEL_SCORE = {"none": 0, "low": 1, "medium": 2, "high": 3}


def _finding(finding_id: int):
    finding = finding_repository.get_finding(finding_id)
    if finding is None:
        raise HTTPException(404, f"Finding {finding_id} was not found")
    return finding


def _assessment(assessment_id: int) -> SeverityAssessmentRead:
    assessment = severity_repository.get_assessment(assessment_id)
    if assessment is None:
        raise HTTPException(404, f"Severity assessment {assessment_id} was not found")
    return assessment


def _suggest(impact: str, exploitability: str, scope_breadth: str, user_interaction: str) -> tuple[str, str]:
    score = LEVEL_SCORE[impact] + LEVEL_SCORE[exploitability] + LEVEL_SCORE[scope_breadth]
    if user_interaction == "not_required":
        score += 1
    if score >= 9:
        severity = "critical"
    elif score >= 7:
        severity = "high"
    elif score >= 4:
        severity = "medium"
    elif score >= 2:
        severity = "low"
    else:
        severity = "informational"
    rationale = f"Impact={impact}, exploitability={exploitability}, scope breadth={scope_breadth}, user interaction={user_interaction}; transparent score={score}."
    return severity, rationale


def list_assessments(finding_id: int | None = None) -> list[SeverityAssessmentRead]:
    if finding_id is not None:
        _finding(finding_id)
    return severity_repository.list_assessments(finding_id)


def create_assessment(payload: SeverityAssessmentCreate) -> SeverityAssessmentRead:
    _finding(payload.finding_id)
    suggested, rationale = _suggest(payload.impact, payload.exploitability, payload.scope_breadth, payload.user_interaction)
    return severity_repository.create_assessment({**payload.model_dump(), "suggested_severity": suggested, "rationale": rationale})


def decide_assessment(assessment_id: int, payload: SeverityAssessmentDecision) -> SeverityAssessmentRead:
    assessment = _assessment(assessment_id)
    if assessment.decision != "pending":
        raise HTTPException(409, "This severity assessment has already been decided")
    if payload.decision == "overridden" and payload.human_severity is None:
        raise HTTPException(422, "human_severity is required when overriding a suggestion")
    if payload.decision == "accepted":
        final_severity = assessment.suggested_severity
    else:
        final_severity = payload.human_severity
    result = severity_repository.decide_assessment(assessment_id, payload.decision, final_severity, payload.reviewer_notes)
    finding_repository.update_finding(assessment.finding_id, {"severity": final_severity})
    if result is None:
        raise HTTPException(404, f"Severity assessment {assessment_id} was not found")
    return result
