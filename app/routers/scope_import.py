from fastapi import APIRouter, status

from app.schemas.programmes import ProgrammeCreate, ProgrammeRead
from app.schemas.scope_import import ScopeTextImport
from app.services import scope_import as scope_import_service
from app.services import programmes as programme_service

router = APIRouter(prefix="/scope-import", tags=["Scope import"])


@router.post("/programme", response_model=ProgrammeRead, status_code=status.HTTP_201_CREATED)
def import_programme_scope(programme: ProgrammeCreate) -> ProgrammeRead:
    """Import a manually exported/approved programme scope definition."""
    return programme_service.create_programme(programme)


@router.post("/text", response_model=ProgrammeRead, status_code=status.HTTP_201_CREATED)
def import_scope_text(payload: ScopeTextImport) -> ProgrammeRead:
    """Parse pasted scope text without fetching or trusting external pages."""
    return scope_import_service.import_scope_text(payload)
