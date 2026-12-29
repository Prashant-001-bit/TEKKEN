"""Human-reviewed vulnerability finding schemas."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

FindingSeverity = Literal["informational", "low", "medium", "high", "critical"]
FindingStatus = Literal["draft", "triage", "accepted", "resolved", "rejected"]
FindingConfidence = Literal["low", "medium", "high"]


class FindingCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    programme_id: int = Field(gt=0)
    recon_result_id: int | None = Field(default=None, gt=0)
    title: str = Field(min_length=5, max_length=200)
    asset: str = Field(min_length=1, max_length=255)
    vulnerability_type: str = Field(min_length=2, max_length=120)
    description: str = Field(min_length=20, max_length=10000)
    impact: str = Field(min_length=10, max_length=5000)
    remediation: str = Field(default="", max_length=5000)
    severity: FindingSeverity = "medium"
    confidence: FindingConfidence = "medium"
    status: FindingStatus = "draft"
    evidence: str = Field(min_length=10, max_length=10000)

    @field_validator("asset", "title", "vulnerability_type", "description", "impact", "evidence")
    @classmethod
    def reject_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("This value cannot be blank")
        return value


class FindingUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    title: str | None = Field(default=None, min_length=5, max_length=200)
    vulnerability_type: str | None = Field(default=None, min_length=2, max_length=120)
    description: str | None = Field(default=None, min_length=20, max_length=10000)
    impact: str | None = Field(default=None, min_length=10, max_length=5000)
    remediation: str | None = Field(default=None, max_length=5000)
    severity: FindingSeverity | None = None
    confidence: FindingConfidence | None = None
    status: FindingStatus | None = None
    evidence: str | None = Field(default=None, min_length=10, max_length=10000)


class FindingRead(FindingCreate):
    id: int
    created_at: str
    updated_at: str
