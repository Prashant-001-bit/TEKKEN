"""Report response schemas."""

from pydantic import BaseModel


class FindingReport(BaseModel):
    finding_id: int
    title: str
    validated_evidence_count: int
    markdown: str
    generated_at: str


class ProgrammeReport(BaseModel):
    programme_id: int
    programme_name: str
    finding_count: int
    validated_evidence_count: int
    markdown: str
    generated_at: str
