import sqlite3

from app.database import get_connection
from app.schemas.automation import AutomationPlanCreate, AutomationPlanRead


def _model(row: sqlite3.Row | None) -> AutomationPlanRead | None:
    return AutomationPlanRead.model_validate(dict(row)) if row is not None else None


def list_plans(programme_id: int | None = None) -> list[AutomationPlanRead]:
    query = "SELECT * FROM automation_plans"
    params = []
    if programme_id is not None:
        query += " WHERE programme_id = ?"
        params.append(programme_id)
    query += " ORDER BY id DESC"
    with get_connection() as connection:
        rows = connection.execute(query, params).fetchall()
    return [_model(row) for row in rows if row is not None]


def create_plan(payload: AutomationPlanCreate) -> AutomationPlanRead:
    with get_connection() as connection:
        cursor = connection.execute(
            "INSERT INTO automation_plans (programme_id, asset, task, schedule, notes) VALUES (?, ?, ?, ?, ?)",
            (payload.programme_id, payload.asset, payload.task, payload.schedule, payload.notes),
        )
        row = connection.execute("SELECT * FROM automation_plans WHERE id = ?", (cursor.lastrowid,)).fetchone()
    result = _model(row)
    if result is None:
        raise RuntimeError("Automation plan was inserted but could not be read back")
    return result


def approve_plan(plan_id: int) -> AutomationPlanRead | None:
    with get_connection() as connection:
        cursor = connection.execute("UPDATE automation_plans SET status = 'approved', updated_at = CURRENT_TIMESTAMP WHERE id = ?", (plan_id,))
        if cursor.rowcount == 0:
            return None
        row = connection.execute("SELECT * FROM automation_plans WHERE id = ?", (plan_id,)).fetchone()
    return _model(row)
