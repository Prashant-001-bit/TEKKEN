from fastapi import APIRouter, Query, status

from app.schemas.toolbox import ToolCommandRead, ToolCommandRequest, ToolInfo, ToolRunRead, ToolRunRequest
from app.services import toolbox as toolbox_service


router = APIRouter(prefix="/toolbox", tags=["Research Toolbox"])


@router.get("/tools", response_model=list[ToolInfo])
def list_tools() -> list[ToolInfo]:
    return toolbox_service.list_tools()


@router.post("/commands", response_model=ToolCommandRead)
def preview_command(payload: ToolCommandRequest) -> ToolCommandRead:
    return toolbox_service.preview_command(payload.tool_id, payload.programme_id, payload.asset)


@router.post("/runs", response_model=ToolRunRead, status_code=status.HTTP_201_CREATED)
def run_tool(payload: ToolRunRequest) -> ToolRunRead:
    return toolbox_service.run_tool(payload)


@router.get("/runs", response_model=list[ToolRunRead])
def list_runs(programme_id: int | None = Query(default=None, gt=0)) -> list[ToolRunRead]:
    return toolbox_service.list_runs(programme_id)
