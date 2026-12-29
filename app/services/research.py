from fastapi import HTTPException

from app.repositories import programmes as programme_repository
from app.repositories import research as research_repository
from app.schemas.research import (
    ResearchSessionCreate, ResearchSessionRead, ResearchSessionUpdate,
    ResearchTaskCreate, ResearchTaskRead, ResearchTaskUpdate,
)
from app.services.scope import is_asset_in_scope


DEFAULT_TASKS = (
    ("Review programme scope and automation rules", "scope_review", "high"),
    ("Import or record passive observations", "passive_collection", "medium"),
    ("Review stored captures for suspicious signals", "capture_analysis", "medium"),
    ("Manually verify any draft hypothesis", "hypothesis_verification", "high"),
    ("Validate evidence before reporting", "evidence_validation", "high"),
    ("Prepare a human-reviewed report", "report_draft", "low"),
)


def _programme_or_404(programme_id: int):
    programme = programme_repository.get_programme(programme_id)
    if programme is None:
        raise HTTPException(404, f"Programme {programme_id} was not found")
    return programme


def _session_or_404(session_id: int) -> ResearchSessionRead:
    session = research_repository.get_session(session_id)
    if session is None:
        raise HTTPException(404, f"Research session {session_id} was not found")
    return session


def create_session(payload: ResearchSessionCreate) -> ResearchSessionRead:
    programme = _programme_or_404(payload.programme_id)
    if payload.asset and not is_asset_in_scope(payload.asset, programme.allowed_assets, programme.excluded_assets):
        raise HTTPException(422, "Research session asset is outside the programme's allowed scope or explicitly excluded")
    session = research_repository.create_session(payload)
    for title, kind, priority in DEFAULT_TASKS:
        research_repository.create_task(session.id, ResearchTaskCreate(title=title, kind=kind, priority=priority))
    return session


def list_sessions(programme_id: int | None = None) -> list[ResearchSessionRead]:
    if programme_id is not None:
        _programme_or_404(programme_id)
    return research_repository.list_sessions(programme_id)


def get_session(session_id: int) -> ResearchSessionRead:
    return _session_or_404(session_id)


def update_session(session_id: int, payload: ResearchSessionUpdate) -> ResearchSessionRead:
    current = _session_or_404(session_id)
    values = payload.model_dump(exclude_unset=True)
    if values.get("asset"):
        programme = _programme_or_404(current.programme_id)
        if not is_asset_in_scope(values["asset"], programme.allowed_assets, programme.excluded_assets):
            raise HTTPException(422, "Research session asset is outside the programme's allowed scope or explicitly excluded")
    updated = research_repository.update_session(session_id, payload)
    if updated is None:
        raise HTTPException(404, f"Research session {session_id} was not found")
    return updated


def create_task(session_id: int, payload: ResearchTaskCreate) -> ResearchTaskRead:
    _session_or_404(session_id)
    return research_repository.create_task(session_id, payload)


def list_tasks(session_id: int) -> list[ResearchTaskRead]:
    _session_or_404(session_id)
    return research_repository.list_tasks(session_id)


def update_task(task_id: int, payload: ResearchTaskUpdate) -> ResearchTaskRead:
    if research_repository.get_task(task_id) is None:
        raise HTTPException(404, f"Research task {task_id} was not found")
    updated = research_repository.update_task(task_id, payload)
    if updated is None:
        raise HTTPException(404, f"Research task {task_id} was not found")
    return updated
