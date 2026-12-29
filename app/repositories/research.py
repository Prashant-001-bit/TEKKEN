import sqlite3
from typing import Any

from app.database import get_connection
from app.schemas.research import (
    ResearchSessionCreate, ResearchSessionRead, ResearchSessionUpdate,
    ResearchTaskCreate, ResearchTaskRead, ResearchTaskUpdate,
)


def _session(row: sqlite3.Row | None) -> ResearchSessionRead | None:
    return ResearchSessionRead.model_validate(dict(row)) if row else None


def _task(row: sqlite3.Row | None) -> ResearchTaskRead | None:
    return ResearchTaskRead.model_validate(dict(row)) if row else None


def create_session(payload: ResearchSessionCreate) -> ResearchSessionRead:
    with get_connection() as connection:
        cursor = connection.execute(
            "INSERT INTO research_sessions (programme_id, name, objective, asset, notes) VALUES (?, ?, ?, ?, ?)",
            (payload.programme_id, payload.name, payload.objective, payload.asset, payload.notes),
        )
        row = connection.execute("SELECT * FROM research_sessions WHERE id = ?", (cursor.lastrowid,)).fetchone()
    result = _session(row)
    if result is None:
        raise RuntimeError("Research session was inserted but could not be read back")
    return result


def list_sessions(programme_id: int | None = None) -> list[ResearchSessionRead]:
    query = "SELECT * FROM research_sessions"
    parameters: list[Any] = []
    if programme_id is not None:
        query += " WHERE programme_id = ?"
        parameters.append(programme_id)
    query += " ORDER BY id DESC"
    with get_connection() as connection:
        rows = connection.execute(query, parameters).fetchall()
    return [_session(row) for row in rows if row is not None]


def get_session(session_id: int) -> ResearchSessionRead | None:
    with get_connection() as connection:
        row = connection.execute("SELECT * FROM research_sessions WHERE id = ?", (session_id,)).fetchone()
    return _session(row)


def update_session(session_id: int, payload: ResearchSessionUpdate) -> ResearchSessionRead | None:
    values = payload.model_dump(exclude_unset=True)
    if not values:
        return get_session(session_id)
    assignments = [f"{field} = ?" for field in values]
    parameters = list(values.values()) + [session_id]
    assignments.append("updated_at = CURRENT_TIMESTAMP")
    with get_connection() as connection:
        cursor = connection.execute(f"UPDATE research_sessions SET {', '.join(assignments)} WHERE id = ?", parameters)
        if cursor.rowcount == 0:
            return None
        row = connection.execute("SELECT * FROM research_sessions WHERE id = ?", (session_id,)).fetchone()
    return _session(row)


def create_task(session_id: int, payload: ResearchTaskCreate) -> ResearchTaskRead:
    with get_connection() as connection:
        cursor = connection.execute(
            "INSERT INTO research_tasks (session_id, title, kind, priority, notes) VALUES (?, ?, ?, ?, ?)",
            (session_id, payload.title, payload.kind, payload.priority, payload.notes),
        )
        row = connection.execute("SELECT * FROM research_tasks WHERE id = ?", (cursor.lastrowid,)).fetchone()
    result = _task(row)
    if result is None:
        raise RuntimeError("Research task was inserted but could not be read back")
    return result


def list_tasks(session_id: int) -> list[ResearchTaskRead]:
    with get_connection() as connection:
        rows = connection.execute("SELECT * FROM research_tasks WHERE session_id = ? ORDER BY id ASC", (session_id,)).fetchall()
    return [_task(row) for row in rows if row is not None]


def get_task(task_id: int) -> ResearchTaskRead | None:
    with get_connection() as connection:
        row = connection.execute("SELECT * FROM research_tasks WHERE id = ?", (task_id,)).fetchone()
    return _task(row)


def update_task(task_id: int, payload: ResearchTaskUpdate) -> ResearchTaskRead | None:
    values = payload.model_dump(exclude_unset=True)
    if not values:
        return get_task(task_id)
    assignments = [f"{field} = ?" for field in values]
    parameters = list(values.values()) + [task_id]
    assignments.append("updated_at = CURRENT_TIMESTAMP")
    with get_connection() as connection:
        cursor = connection.execute(f"UPDATE research_tasks SET {', '.join(assignments)} WHERE id = ?", parameters)
        if cursor.rowcount == 0:
            return None
        row = connection.execute("SELECT * FROM research_tasks WHERE id = ?", (task_id,)).fetchone()
    return _task(row)
