from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


ResearchSessionStatus = Literal["planned", "active", "paused", "completed", "archived"]
ResearchTaskKind = Literal[
    "scope_review", "passive_collection", "capture_analysis",
    "hypothesis_verification", "evidence_validation", "report_draft",
]
ResearchTaskPriority = Literal["low", "medium", "high"]
ResearchTaskStatus = Literal["todo", "in_progress", "done", "skipped"]


class ResearchSessionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    programme_id: int = Field(gt=0)
    name: str = Field(min_length=2, max_length=120)
    objective: str = Field(min_length=10, max_length=2000)
    asset: str = Field(default="", max_length=255)
    notes: str = Field(default="", max_length=5000)


class ResearchSessionUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str | None = Field(default=None, min_length=2, max_length=120)
    objective: str | None = Field(default=None, min_length=10, max_length=2000)
    asset: str | None = Field(default=None, max_length=255)
    notes: str | None = Field(default=None, max_length=5000)
    status: ResearchSessionStatus | None = None


class ResearchSessionRead(ResearchSessionCreate):
    id: int
    status: ResearchSessionStatus
    created_at: str
    updated_at: str


class ResearchTaskCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    title: str = Field(min_length=3, max_length=160)
    kind: ResearchTaskKind
    priority: ResearchTaskPriority = "medium"
    notes: str = Field(default="", max_length=5000)


class ResearchTaskUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    title: str | None = Field(default=None, min_length=3, max_length=160)
    priority: ResearchTaskPriority | None = None
    status: ResearchTaskStatus | None = None
    notes: str | None = Field(default=None, max_length=5000)


class ResearchTaskRead(ResearchTaskCreate):
    id: int
    session_id: int
    status: ResearchTaskStatus
    created_at: str
    updated_at: str
