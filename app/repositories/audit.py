import sqlite3

from app.database import get_connection
from app.schemas.audit import AuditEventRead


def record_event(action: str, resource: str, resource_id: int | None, method: str, path: str, status_code: int) -> None:
    with get_connection() as connection:
        connection.execute(
            "INSERT INTO audit_events (action, resource, resource_id, method, path, status_code) VALUES (?, ?, ?, ?, ?, ?)",
            (action, resource, resource_id, method, path, status_code),
        )


def list_events(limit: int = 100) -> list[AuditEventRead]:
    with get_connection() as connection:
        rows = connection.execute("SELECT * FROM audit_events ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    return [AuditEventRead.model_validate(dict(row)) for row in rows if isinstance(row, sqlite3.Row)]
