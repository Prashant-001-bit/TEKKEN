"""Transparent severity assessment schemas."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

AssessmentLevel = Literal["none", "low", "medium", "high"]
AssessmentDecision = Literal["pending", "accepted", "overridden"]
Severity = Literal["informational", "low", "medium", "high", "critical"]


class SeverityAssessmentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    finding_id: int = Field(gt=0)
    impact: AssessmentLevel
    exploitability: AssessmentLevel
    scope_breadth: AssessmentLevel
    user_interaction: Literal["required", "not_required"]
    notes: str = Field(default="", max_length=5000)


class SeverityAssessmentDecision(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    decision: Literal["accepted", "overridden"]
    human_severity: Severity | None = None
    reviewer_notes: str = Field(default="", max_length=5000)


class SeverityAssessmentRead(SeverityAssessmentCreate):
    id: int
    suggested_severity: Severity
    rationale: str
    decision: AssessmentDecision
    human_severity: Severity | None
    reviewer_notes: str
    created_at: str
    updated_at: str
