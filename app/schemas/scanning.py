from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

ScanStatus = Literal["planned", "approved", "running", "completed", "failed", "cancelled"]


class ScanJobCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    programme_id: int = Field(gt=0)
    asset: str = Field(min_length=1, max_length=2048)
    notes: str = Field(default="", max_length=5000)


class ScanJobRead(ScanJobCreate):
    id: int
    status: ScanStatus
    result: str
    created_at: str
    updated_at: str
