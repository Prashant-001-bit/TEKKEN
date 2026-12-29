"""Reconnaissance result request and response schemas."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


ReconResultType = Literal[
    "subdomain", "endpoint", "technology", "port", "dns", "certificate", "other"
]
ReconReviewStatus = Literal["new", "reviewed", "rejected"]
ReconConfidence = Literal["low", "medium", "high"]


class ReconResultCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    programme_id: int = Field(gt=0)
    asset: str = Field(min_length=1, max_length=255)
    result_type: ReconResultType
    value: str = Field(min_length=1, max_length=2000)
    source: str = Field(min_length=2, max_length=120)
    source_url: str = Field(default="", max_length=2048)
    collected_at: datetime | None = None
    review_status: ReconReviewStatus = "new"
    confidence: ReconConfidence = "medium"
    notes: str = Field(default="", max_length=10000)

    @field_validator("asset", "value", "source")
    @classmethod
    def reject_blank_values(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("This value cannot be blank")
        return value


class ReconResultUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    value: str | None = Field(default=None, min_length=1, max_length=2000)
    source: str | None = Field(default=None, min_length=2, max_length=120)
    source_url: str | None = Field(default=None, max_length=2048)
    review_status: ReconReviewStatus | None = None
    confidence: ReconConfidence | None = None
    notes: str | None = Field(default=None, max_length=10000)


class ReconResultRead(ReconResultCreate):
    id: int
    created_at: str
    updated_at: str
