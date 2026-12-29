from pydantic import BaseModel, ConfigDict, Field

from app.schemas.programmes import ProgrammeStatus


class ScopeTextImport(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str = Field(min_length=2, max_length=120)
    platform: str = Field(min_length=2, max_length=80)
    raw_scope: str = Field(min_length=3, max_length=50000)
    automation_rules: str = Field(default="", max_length=4000)
    notes: str = Field(default="", max_length=10000)
    status: ProgrammeStatus = "active"
