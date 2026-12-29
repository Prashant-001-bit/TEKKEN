"""Persistence helpers for local analysis history."""

import sqlite3

from app.database import get_connection
from app.schemas.analysis import AnalysisRunRead


def _model(row: sqlite3.Row | None) -> AnalysisRunRead | None:
    return AnalysisRunRead.model_validate(dict(row)) if row is not None else None


def create_run(
    programme_id: int,
    capture_id: int | None,
    candidates_created: int,
    status: str,
    message: str,
) -> AnalysisRunRead:
    with get_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO analysis_runs
                (programme_id, capture_id, candidates_created, status, message)
            VALUES (?, ?, ?, ?, ?)
            """,
            (programme_id, capture_id, candidates_created, status, message),
        )
        row = connection.execute(
            "SELECT * FROM analysis_runs WHERE id = ?", (cursor.lastrowid,)
        ).fetchone()
    result = _model(row)
    if result is None:
        raise RuntimeError("Analysis run was inserted but could not be read back")
    return result


def list_runs(programme_id: int | None = None) -> list[AnalysisRunRead]:
    query = "SELECT * FROM analysis_runs"
    parameters: list[int] = []
    if programme_id is not None:
        query += " WHERE programme_id = ?"
        parameters.append(programme_id)
    query += " ORDER BY id DESC"
    with get_connection() as connection:
        rows = connection.execute(query, parameters).fetchall()
    return [_model(row) for row in rows if row is not None]
