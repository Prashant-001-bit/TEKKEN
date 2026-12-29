"""Severity assessment persistence operations."""

import sqlite3
from typing import Any

from app.database import get_connection
from app.schemas.severity import SeverityAssessmentCreate, SeverityAssessmentRead


def _row_to_model(row: sqlite3.Row | None) -> SeverityAssessmentRead | None:
    return SeverityAssessmentRead.model_validate(dict(row)) if row is not None else None


def list_assessments(finding_id: int | None = None) -> list[SeverityAssessmentRead]:
    query = "SELECT * FROM severity_assessments"
    parameters: list[Any] = []
    if finding_id is not None:
        query += " WHERE finding_id = ?"
        parameters.append(finding_id)
    query += " ORDER BY id DESC"
    with get_connection() as connection:
        rows = connection.execute(query, parameters).fetchall()
    return [_row_to_model(row) for row in rows if row is not None]


def get_assessment(assessment_id: int) -> SeverityAssessmentRead | None:
    with get_connection() as connection:
        row = connection.execute("SELECT * FROM severity_assessments WHERE id = ?", (assessment_id,)).fetchone()
    return _row_to_model(row)


def create_assessment(values: dict[str, Any]) -> SeverityAssessmentRead:
    with get_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO severity_assessments
                (finding_id, impact, exploitability, scope_breadth, user_interaction,
                 notes, suggested_severity, rationale)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (values["finding_id"], values["impact"], values["exploitability"],
             values["scope_breadth"], values["user_interaction"], values["notes"],
             values["suggested_severity"], values["rationale"]),
        )
        row = connection.execute("SELECT * FROM severity_assessments WHERE id = ?", (cursor.lastrowid,)).fetchone()
    result = _row_to_model(row)
    if result is None:
        raise RuntimeError("Assessment was inserted but could not be read back")
    return result


def decide_assessment(assessment_id: int, decision: str, human_severity: str | None, reviewer_notes: str) -> SeverityAssessmentRead | None:
    with get_connection() as connection:
        cursor = connection.execute(
            """
            UPDATE severity_assessments
            SET decision = ?, human_severity = ?, reviewer_notes = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (decision, human_severity, reviewer_notes, assessment_id),
        )
        if cursor.rowcount == 0:
            return None
        row = connection.execute("SELECT * FROM severity_assessments WHERE id = ?", (assessment_id,)).fetchone()
    return _row_to_model(row)
