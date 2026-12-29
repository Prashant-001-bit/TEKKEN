"""Reconnaissance result persistence operations."""

import sqlite3
from datetime import datetime, timezone
from typing import Any

from app.database import get_connection
from app.schemas.recon import ReconResultCreate, ReconResultRead


def _serialize_datetime(value: datetime | None) -> str | None:
    if value is None:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.isoformat()


def _row_to_model(row: sqlite3.Row | None) -> ReconResultRead | None:
    return ReconResultRead.model_validate(dict(row)) if row is not None else None


def list_results(programme_id: int | None = None, review_status: str | None = None, result_type: str | None = None, limit: int | None = None, offset: int = 0) -> list[ReconResultRead]:
    query = "SELECT * FROM recon_results"
    clauses: list[str] = []
    parameters: list[Any] = []
    if programme_id is not None:
        clauses.append("programme_id = ?")
        parameters.append(programme_id)
    if review_status:
        clauses.append("review_status = ?")
        parameters.append(review_status)
    if result_type:
        clauses.append("result_type = ?")
        parameters.append(result_type)
    if clauses:
        query += " WHERE " + " AND ".join(clauses)
    query += " ORDER BY id DESC"
    if limit is not None:
        query += " LIMIT ? OFFSET ?"
        parameters.extend([limit, offset])
    with get_connection() as connection:
        rows = connection.execute(query, parameters).fetchall()
    return [_row_to_model(row) for row in rows if row is not None]


def get_result(result_id: int) -> ReconResultRead | None:
    with get_connection() as connection:
        row = connection.execute("SELECT * FROM recon_results WHERE id = ?", (result_id,)).fetchone()
    return _row_to_model(row)


def create_result(result: ReconResultCreate) -> ReconResultRead:
    with get_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO recon_results
                (programme_id, asset, result_type, value, source, source_url,
                 collected_at, review_status, confidence, notes)
            VALUES (?, ?, ?, ?, ?, ?, COALESCE(?, CURRENT_TIMESTAMP), ?, ?, ?)
            """,
            (result.programme_id, result.asset, result.result_type, result.value,
             result.source, result.source_url, _serialize_datetime(result.collected_at),
             result.review_status, result.confidence, result.notes),
        )
        row = connection.execute("SELECT * FROM recon_results WHERE id = ?", (cursor.lastrowid,)).fetchone()
    created = _row_to_model(row)
    if created is None:
        raise RuntimeError("Recon result was inserted but could not be read back")
    return created


def update_result(result_id: int, values: dict[str, Any]) -> ReconResultRead | None:
    assignments: list[str] = []
    parameters: list[Any] = []
    for field in ("value", "source", "source_url", "review_status", "confidence", "notes"):
        if field in values:
            assignments.append(f"{field} = ?")
            parameters.append(values[field])
    if not assignments:
        return get_result(result_id)
    assignments.append("updated_at = CURRENT_TIMESTAMP")
    parameters.append(result_id)
    with get_connection() as connection:
        cursor = connection.execute(f"UPDATE recon_results SET {', '.join(assignments)} WHERE id = ?", parameters)
        if cursor.rowcount == 0:
            return None
        row = connection.execute("SELECT * FROM recon_results WHERE id = ?", (result_id,)).fetchone()
    return _row_to_model(row)


def delete_result(result_id: int) -> bool:
    with get_connection() as connection:
        cursor = connection.execute("DELETE FROM recon_results WHERE id = ?", (result_id,))
    return cursor.rowcount > 0
