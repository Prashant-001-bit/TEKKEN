import sqlite3

from app.database import get_connection
from app.schemas.toolbox import ToolRunRead


def _model(row: sqlite3.Row | None) -> ToolRunRead | None:
    return ToolRunRead.model_validate(dict(row)) if row is not None else None


def create_run(
    tool_id: str,
    programme_id: int,
    asset: str,
    command: str,
    status: str,
    output: str,
) -> ToolRunRead:
    with get_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO tool_runs (tool_id, programme_id, asset, command, status, output)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (tool_id, programme_id, asset, command, status, output),
        )
        row = connection.execute(
            "SELECT * FROM tool_runs WHERE id = ?", (cursor.lastrowid,)
        ).fetchone()
    result = _model(row)
    if result is None:
        raise RuntimeError("Tool run was inserted but could not be read back")
    return result


def list_runs(programme_id: int | None = None) -> list[ToolRunRead]:
    query = "SELECT * FROM tool_runs"
    params: list[int] = []
    if programme_id is not None:
        query += " WHERE programme_id = ?"
        params.append(programme_id)
    query += " ORDER BY id DESC"
    with get_connection() as connection:
        rows = connection.execute(query, params).fetchall()
    return [_model(row) for row in rows if row is not None]
