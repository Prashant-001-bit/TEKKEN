import sqlite3

from app.database import get_connection
from app.schemas.scanning import ScanJobCreate, ScanJobRead


def _model(row: sqlite3.Row | None) -> ScanJobRead | None:
    return ScanJobRead.model_validate(dict(row)) if row is not None else None


def create_job(payload: ScanJobCreate) -> ScanJobRead:
    with get_connection() as connection:
        cursor = connection.execute("INSERT INTO scan_jobs (programme_id, asset, notes) VALUES (?, ?, ?)", (payload.programme_id, payload.asset, payload.notes))
        row = connection.execute("SELECT * FROM scan_jobs WHERE id = ?", (cursor.lastrowid,)).fetchone()
    result = _model(row)
    if result is None:
        raise RuntimeError("Scan job was inserted but could not be read back")
    return result


def get_job(job_id: int) -> ScanJobRead | None:
    with get_connection() as connection:
        row = connection.execute("SELECT * FROM scan_jobs WHERE id = ?", (job_id,)).fetchone()
    return _model(row)


def list_jobs(programme_id: int | None = None) -> list[ScanJobRead]:
    query = "SELECT * FROM scan_jobs"
    params = []
    if programme_id is not None:
        query += " WHERE programme_id = ?"
        params.append(programme_id)
    query += " ORDER BY id DESC"
    with get_connection() as connection:
        rows = connection.execute(query, params).fetchall()
    return [_model(row) for row in rows if row is not None]


def update_job(job_id: int, status: str, result: str = "") -> ScanJobRead | None:
    with get_connection() as connection:
        cursor = connection.execute("UPDATE scan_jobs SET status = ?, result = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?", (status, result, job_id))
        if cursor.rowcount == 0:
            return None
        row = connection.execute("SELECT * FROM scan_jobs WHERE id = ?", (job_id,)).fetchone()
    return _model(row)
