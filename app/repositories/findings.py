"""Finding persistence operations."""

import sqlite3
from typing import Any

from app.database import get_connection
from app.schemas.findings import FindingCreate, FindingRead


def _row_to_model(row: sqlite3.Row | None) -> FindingRead | None:
    return FindingRead.model_validate(dict(row)) if row is not None else None


def list_findings(programme_id: int | None = None, status: str | None = None, severity: str | None = None, limit: int | None = None, offset: int = 0) -> list[FindingRead]:
    query = "SELECT * FROM findings"
    clauses: list[str] = []
    parameters: list[Any] = []
    if programme_id is not None:
        clauses.append("programme_id = ?")
        parameters.append(programme_id)
    if status:
        clauses.append("status = ?")
        parameters.append(status)
    if severity:
        clauses.append("severity = ?")
        parameters.append(severity)
    if clauses:
        query += " WHERE " + " AND ".join(clauses)
    query += " ORDER BY id DESC"
    if limit is not None:
        query += " LIMIT ? OFFSET ?"
        parameters.extend([limit, offset])
    with get_connection() as connection:
        rows = connection.execute(query, parameters).fetchall()
    return [_row_to_model(row) for row in rows if row is not None]


def get_finding(finding_id: int) -> FindingRead | None:
    with get_connection() as connection:
        row = connection.execute("SELECT * FROM findings WHERE id = ?", (finding_id,)).fetchone()
    return _row_to_model(row)


def create_finding(finding: FindingCreate) -> FindingRead:
    with get_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO findings
                (programme_id, recon_result_id, title, asset, vulnerability_type,
                 description, impact, remediation, severity, confidence, status, evidence)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (finding.programme_id, finding.recon_result_id, finding.title, finding.asset,
             finding.vulnerability_type, finding.description, finding.impact,
             finding.remediation, finding.severity, finding.confidence, finding.status,
             finding.evidence),
        )
        row = connection.execute("SELECT * FROM findings WHERE id = ?", (cursor.lastrowid,)).fetchone()
    result = _row_to_model(row)
    if result is None:
        raise RuntimeError("Finding was inserted but could not be read back")
    return result


def update_finding(finding_id: int, values: dict[str, Any]) -> FindingRead | None:
    fields = ("title", "vulnerability_type", "description", "impact", "remediation", "severity", "confidence", "status", "evidence")
    assignments = [f"{field} = ?" for field in fields if field in values]
    parameters = [values[field] for field in fields if field in values]
    if not assignments:
        return get_finding(finding_id)
    assignments.append("updated_at = CURRENT_TIMESTAMP")
    parameters.append(finding_id)
    with get_connection() as connection:
        cursor = connection.execute(f"UPDATE findings SET {', '.join(assignments)} WHERE id = ?", parameters)
        if cursor.rowcount == 0:
            return None
        row = connection.execute("SELECT * FROM findings WHERE id = ?", (finding_id,)).fetchone()
    return _row_to_model(row)


def delete_finding(finding_id: int) -> bool:
    with get_connection() as connection:
        cursor = connection.execute("DELETE FROM findings WHERE id = ?", (finding_id,))
    return cursor.rowcount > 0
