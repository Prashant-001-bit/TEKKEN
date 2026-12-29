from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


ToolStatus = Literal["ready", "not_installed", "manual_only", "import_only", "built_in"]
ToolRisk = Literal["low", "medium", "high"]
ToolRunStatus = Literal["completed", "failed"]


class ToolInfo(BaseModel):
    id: str
    name: str
    description: str
    category: str
    status: ToolStatus
    risk: ToolRisk
    executable: str | None = None
    command_hint: str
    human_approval_required: bool = True
    safety_note: str


class ToolCommandRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    tool_id: str = Field(min_length=2, max_length=40)
    programme_id: int = Field(gt=0)
    asset: str = Field(min_length=1, max_length=2048)


class ToolCommandRead(ToolCommandRequest):
    command: str
    safety_note: str


class ToolRunRequest(ToolCommandRequest):
    human_approved: bool = False


class ToolRunRead(ToolRunRequest):
    id: int
    status: ToolRunStatus
    command: str
    output: str
    created_at: str
