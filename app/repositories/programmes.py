"""Programme persistence operations."""

import json
import sqlite3
from typing import Any

from app.database import get_connection
from app.schemas.programmes import ProgrammeCreate, ProgrammeRead


def _row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    item = dict(row)
    item["allowed_assets"] = json.loads(item["allowed_assets"])
    item["excluded_assets"] = json.loads(item["excluded_assets"])
    return item


def _row_to_model(row: sqlite3.Row | None) -> ProgrammeRead | None:
    return ProgrammeRead.model_validate(_row_to_dict(row)) if row else None


def list_programmes(search: str | None = None, status: str | None = None, limit: int | None = None, offset: int = 0) -> list[ProgrammeRead]:
    query = "SELECT * FROM programmes"
    clauses: list[str] = []
    parameters: list[str] = []

    if search:
        clauses.append("(name LIKE ? OR platform LIKE ?)")
        search_value = f"%{search.strip()}%"
        parameters.extend([search_value, search_value])
    if status:
        clauses.append("status = ?")
        parameters.append(status)

    if clauses:
        query += " WHERE " + " AND ".join(clauses)
    query += " ORDER BY id DESC"
    if limit is not None:
        query += " LIMIT ? OFFSET ?"
        parameters.extend([limit, offset])

    with get_connection() as connection:
        rows = connection.execute(query, parameters).fetchall()
    return [_row_to_model(row) for row in rows if row is not None]


def get_programme(programme_id: int) -> ProgrammeRead | None:
    with get_connection() as connection:
        row = connection.execute(
            "SELECT * FROM programmes WHERE id = ?", (programme_id,)
        ).fetchone()
    return _row_to_model(row)


def create_programme(programme: ProgrammeCreate) -> ProgrammeRead:
    with get_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO programmes
                (name, platform, allowed_assets, excluded_assets,
                 automation_rules, notes, status, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            """,
            (
                programme.name,
                programme.platform,
                json.dumps(programme.allowed_assets),
                json.dumps(programme.excluded_assets),
                programme.automation_rules,
                programme.notes,
                programme.status,
            ),
        )
        programme_id = cursor.lastrowid
        row = connection.execute(
            "SELECT * FROM programmes WHERE id = ?", (programme_id,)
        ).fetchone()

    result = _row_to_model(row)
    if result is None:  # pragma: no cover - defensive guard for a failed insert
        raise RuntimeError("Programme was inserted but could not be read back")
    return result


def update_programme(programme_id: int, values: dict[str, Any]) -> ProgrammeRead | None:
    assignments: list[str] = []
    parameters: list[Any] = []

    for field in (
        "name",
        "platform",
        "automation_rules",
        "notes",
        "status",
    ):
        if field in values:
            assignments.append(f"{field} = ?")
            parameters.append(values[field])

    for field in ("allowed_assets", "excluded_assets"):
        if field in values:
            assignments.append(f"{field} = ?")
            parameters.append(json.dumps(values[field]))

    if not assignments:
        return get_programme(programme_id)

    assignments.append("updated_at = CURRENT_TIMESTAMP")
    parameters.append(programme_id)

    with get_connection() as connection:
        cursor = connection.execute(
            f"UPDATE programmes SET {', '.join(assignments)} WHERE id = ?", parameters
        )
        if cursor.rowcount == 0:
            return None
        row = connection.execute(
            "SELECT * FROM programmes WHERE id = ?", (programme_id,)
        ).fetchone()
    return _row_to_model(row)


def delete_programme(programme_id: int) -> bool:
    with get_connection() as connection:
        cursor = connection.execute(
            "DELETE FROM programmes WHERE id = ?", (programme_id,)
        )
    return cursor.rowcount > 0
