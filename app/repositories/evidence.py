"""Evidence persistence operations."""

import sqlite3
from typing import Any

from app.database import get_connection
from app.schemas.evidence import EvidenceCreate, EvidenceRead


def _row_to_model(row: sqlite3.Row | None) -> EvidenceRead | None:
    return EvidenceRead.model_validate(dict(row)) if row is not None else None


def list_evidence(finding_id: int | None = None, evidence_status: str | None = None) -> list[EvidenceRead]:
    query = "SELECT * FROM evidence"
    clauses: list[str] = []
    parameters: list[Any] = []
    if finding_id is not None:
        clauses.append("finding_id = ?")
        parameters.append(finding_id)
    if evidence_status:
        clauses.append("status = ?")
        parameters.append(evidence_status)
    if clauses:
        query += " WHERE " + " AND ".join(clauses)
    query += " ORDER BY id DESC"
    with get_connection() as connection:
        rows = connection.execute(query, parameters).fetchall()
    return [_row_to_model(row) for row in rows if row is not None]


def get_evidence(evidence_id: int) -> EvidenceRead | None:
    with get_connection() as connection:
        row = connection.execute("SELECT * FROM evidence WHERE id = ?", (evidence_id,)).fetchone()
    return _row_to_model(row)


def create_evidence(evidence: EvidenceCreate) -> EvidenceRead:
    with get_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO evidence
                (finding_id, kind, title, content, source, status, validator_notes)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (evidence.finding_id, evidence.kind, evidence.title, evidence.content,
             evidence.source, evidence.status, evidence.validator_notes),
        )
        row = connection.execute("SELECT * FROM evidence WHERE id = ?", (cursor.lastrowid,)).fetchone()
    result = _row_to_model(row)
    if result is None:
        raise RuntimeError("Evidence was inserted but could not be read back")
    return result


def update_evidence(evidence_id: int, values: dict[str, Any]) -> EvidenceRead | None:
    fields = ("title", "content", "source", "status", "validator_notes")
    assignments = [f"{field} = ?" for field in fields if field in values]
    parameters = [values[field] for field in fields if field in values]
    if not assignments:
        return get_evidence(evidence_id)
    assignments.append("updated_at = CURRENT_TIMESTAMP")
    parameters.append(evidence_id)
    with get_connection() as connection:
        cursor = connection.execute(f"UPDATE evidence SET {', '.join(assignments)} WHERE id = ?", parameters)
        if cursor.rowcount == 0:
            return None
        row = connection.execute("SELECT * FROM evidence WHERE id = ?", (evidence_id,)).fetchone()
    return _row_to_model(row)


def delete_evidence(evidence_id: int) -> bool:
    with get_connection() as connection:
        cursor = connection.execute("DELETE FROM evidence WHERE id = ?", (evidence_id,))
    return cursor.rowcount > 0
