from fastapi import HTTPException

from app.schemas.programmes import ProgrammeCreate, ProgrammeRead
from app.schemas.scope_import import ScopeTextImport
from app.services import programmes as programme_service


def parse_scope_text(raw_scope: str) -> tuple[list[str], list[str]]:
    allowed: list[str] = []
    excluded: list[str] = []
    mode = "allowed"
    for raw_line in raw_scope.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        lowered = line.casefold()
        if lowered in {"in scope", "in-scope", "allowed", "allowed assets"}:
            mode = "allowed"
            continue
        if lowered in {"out of scope", "out-of-scope", "excluded", "excluded assets"}:
            mode = "excluded"
            continue
        if lowered.startswith(("exclude:", "excluded:", "out:", "- ")):
            mode = "excluded"
            line = line.split(":", 1)[1].strip() if ":" in line else line[2:].strip()
        elif lowered.startswith(("allow:", "allowed:", "in:", "+ ")):
            mode = "allowed"
            line = line.split(":", 1)[1].strip() if ":" in line else line[2:].strip()
        if line:
            (excluded if mode == "excluded" else allowed).append(line)
    if not allowed:
        raise HTTPException(422, "The scope text did not contain any allowed assets")
    return allowed, excluded


def import_scope_text(payload: ScopeTextImport) -> ProgrammeRead:
    allowed, excluded = parse_scope_text(payload.raw_scope)
    programme = ProgrammeCreate(
        name=payload.name,
        platform=payload.platform,
        allowed_assets=allowed,
        excluded_assets=excluded,
        automation_rules=payload.automation_rules,
        notes=payload.notes,
        status=payload.status,
    )
    return programme_service.create_programme(programme)
