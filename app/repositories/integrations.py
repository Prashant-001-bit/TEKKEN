import sqlite3

from app.database import get_connection
from app.schemas.integrations import BurpCaptureCreate, BurpCaptureRead


def _model(row: sqlite3.Row | None) -> BurpCaptureRead | None:
    return BurpCaptureRead.model_validate(dict(row)) if row is not None else None


def create_burp_capture(payload: BurpCaptureCreate, request: str, response: str) -> BurpCaptureRead:
    with get_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO burp_captures
                (programme_id, session_id, asset, method, url, status_code, request, response, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (payload.programme_id, payload.session_id, payload.asset, payload.method, payload.url,
             payload.status_code, request, response, payload.notes),
        )
        row = connection.execute("SELECT * FROM burp_captures WHERE id = ?", (cursor.lastrowid,)).fetchone()
    result = _model(row)
    if result is None:
        raise RuntimeError("Burp capture was inserted but could not be read back")
    return result


def get_burp_capture(capture_id: int) -> BurpCaptureRead | None:
    with get_connection() as connection:
        row = connection.execute("SELECT * FROM burp_captures WHERE id = ?", (capture_id,)).fetchone()
    return _model(row)


def list_burp_captures(programme_id: int | None = None, limit: int | None = None, offset: int = 0) -> list[BurpCaptureRead]:
    query = "SELECT * FROM burp_captures"
    params = []
    if programme_id is not None:
        query += " WHERE programme_id = ?"
        params.append(programme_id)
    query += " ORDER BY id DESC"
    if limit is not None:
        query += " LIMIT ? OFFSET ?"
        params.extend([limit, offset])
    with get_connection() as connection:
        rows = connection.execute(query, params).fetchall()
    return [_model(row) for row in rows if row is not None]
