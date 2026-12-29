from fastapi import APIRouter, status

from app.repositories.programmes import create_programme, list_programmes
from app.schemas.transfer import ProgrammeExport, ProgrammeImport, WorkspaceExport, WorkspaceRestoreResult
from app.services.transfer import export_workspace, restore_workspace

router = APIRouter(prefix="/transfer", tags=["Import / Export"])


@router.get("/programmes", response_model=ProgrammeExport)
def export_programmes() -> ProgrammeExport:
    return ProgrammeExport(programmes=list_programmes())


@router.post("/programmes", response_model=ProgrammeExport, status_code=status.HTTP_201_CREATED)
def import_programmes(payload: ProgrammeImport) -> ProgrammeExport:
    imported = [create_programme(programme) for programme in payload.programmes]
    return ProgrammeExport(programmes=imported)


@router.get("/workspace", response_model=WorkspaceExport)
def workspace_export() -> WorkspaceExport:
    return export_workspace()


@router.post("/workspace", response_model=WorkspaceRestoreResult, status_code=status.HTTP_201_CREATED)
def workspace_restore(payload: WorkspaceExport) -> WorkspaceRestoreResult:
    return restore_workspace(payload)
