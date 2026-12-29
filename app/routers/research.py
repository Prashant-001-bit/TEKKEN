from fastapi import APIRouter, Query, status

from app.schemas.research import (
    ResearchSessionCreate, ResearchSessionRead, ResearchSessionUpdate,
    ResearchTaskCreate, ResearchTaskRead, ResearchTaskUpdate,
)
from app.services import research as research_service

router = APIRouter(prefix="/research-sessions", tags=["Research Sessions"])


@router.post("", response_model=ResearchSessionRead, status_code=status.HTTP_201_CREATED)
def create_session(payload: ResearchSessionCreate) -> ResearchSessionRead:
    return research_service.create_session(payload)


@router.get("", response_model=list[ResearchSessionRead])
def list_sessions(programme_id: int | None = Query(default=None, gt=0)) -> list[ResearchSessionRead]:
    return research_service.list_sessions(programme_id)


@router.get("/{session_id}", response_model=ResearchSessionRead)
def get_session(session_id: int) -> ResearchSessionRead:
    return research_service.get_session(session_id)


@router.patch("/{session_id}", response_model=ResearchSessionRead)
def update_session(session_id: int, payload: ResearchSessionUpdate) -> ResearchSessionRead:
    return research_service.update_session(session_id, payload)


@router.post("/{session_id}/tasks", response_model=ResearchTaskRead, status_code=status.HTTP_201_CREATED)
def create_task(session_id: int, payload: ResearchTaskCreate) -> ResearchTaskRead:
    return research_service.create_task(session_id, payload)


@router.get("/{session_id}/tasks", response_model=list[ResearchTaskRead])
def list_tasks(session_id: int) -> list[ResearchTaskRead]:
    return research_service.list_tasks(session_id)


@router.patch("/tasks/{task_id}", response_model=ResearchTaskRead)
def update_task(task_id: int, payload: ResearchTaskUpdate) -> ResearchTaskRead:
    return research_service.update_task(task_id, payload)
