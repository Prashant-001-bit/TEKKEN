from pydantic import BaseModel
from typing import Literal

from app.schemas.findings import FindingRead


class AnalysisResponse(BaseModel):
    capture_id: int
    candidates: list[FindingRead]
    message: str


class BatchAnalysisResponse(BaseModel):
    programme_id: int
    captures_analyzed: int
    candidates_created: int
    message: str


class AnalysisRunRead(BaseModel):
    id: int
    programme_id: int
    capture_id: int | None = None
    candidates_created: int
    status: Literal["completed", "failed", "partial"]
    message: str
    created_at: str
