from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

AutomationTask = Literal["passive_inventory", "recon_import", "evidence_review"]
AutomationStatus = Literal["planned", "approved", "cancelled"]


class AutomationPlanCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    programme_id: int = Field(gt=0)
    asset: str = Field(min_length=1, max_length=255)
    task: AutomationTask
    schedule: str = Field(min_length=2, max_length=120)
    notes: str = Field(default="", max_length=5000)


class AutomationPlanRead(AutomationPlanCreate):
    id: int
    status: AutomationStatus
    created_at: str
    updated_at: str
