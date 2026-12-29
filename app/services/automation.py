from fastapi import HTTPException

from app.repositories import automation as automation_repository
from app.repositories import programmes as programme_repository
from app.schemas.automation import AutomationPlanCreate, AutomationPlanRead
from app.services.scope import is_asset_in_scope


def create_plan(payload: AutomationPlanCreate) -> AutomationPlanRead:
    programme = programme_repository.get_programme(payload.programme_id)
    if programme is None:
        raise HTTPException(404, f"Programme {payload.programme_id} was not found")
    if not is_asset_in_scope(payload.asset, programme.allowed_assets, programme.excluded_assets):
        raise HTTPException(422, "Automation target is outside the programme's allowed scope or is explicitly excluded")
    return automation_repository.create_plan(payload)


def list_plans(programme_id: int | None = None) -> list[AutomationPlanRead]:
    if programme_id is not None and programme_repository.get_programme(programme_id) is None:
        raise HTTPException(404, f"Programme {programme_id} was not found")
    return automation_repository.list_plans(programme_id)


def approve_plan(plan_id: int) -> AutomationPlanRead:
    plan = automation_repository.approve_plan(plan_id)
    if plan is None:
        raise HTTPException(404, f"Automation plan {plan_id} was not found")
    return plan
