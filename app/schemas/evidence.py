"""Evidence records and human validation schemas."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

EvidenceKind = Literal["request", "response", "screenshot", "log", "note", "other"]
EvidenceStatus = Literal["unreviewed", "validated", "rejected"]


class EvidenceCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    finding_id: int = Field(gt=0)
    kind: EvidenceKind
    title: str = Field(min_length=3, max_length=160)
    content: str = Field(min_length=10, max_length=20000)
    source: str = Field(min_length=2, max_length=160)
    status: EvidenceStatus = "unreviewed"
    validator_notes: str = Field(default="", max_length=5000)

    @field_validator("title", "content", "source")
    @classmethod
    def reject_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("This value cannot be blank")
        return value


class EvidenceUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    title: str | None = Field(default=None, min_length=3, max_length=160)
    content: str | None = Field(default=None, min_length=10, max_length=20000)
    source: str | None = Field(default=None, min_length=2, max_length=160)
    status: EvidenceStatus | None = None
    validator_notes: str | None = Field(default=None, max_length=5000)


class EvidenceRead(EvidenceCreate):
    id: int
    created_at: str
    updated_at: str
