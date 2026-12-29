from fastapi import APIRouter, Query, status

from app.schemas.automation import AutomationPlanCreate, AutomationPlanRead
from app.services import automation as automation_service

router = APIRouter(prefix="/automation", tags=["Automation"])


@router.post("/plans", response_model=AutomationPlanRead, status_code=status.HTTP_201_CREATED)
def create_plan(plan: AutomationPlanCreate) -> AutomationPlanRead:
    return automation_service.create_plan(plan)


@router.get("/plans", response_model=list[AutomationPlanRead])
def list_plans(programme_id: int | None = Query(default=None, gt=0)) -> list[AutomationPlanRead]:
    return automation_service.list_plans(programme_id)


@router.post("/plans/{plan_id}/approve", response_model=AutomationPlanRead)
def approve_plan(plan_id: int) -> AutomationPlanRead:
    return automation_service.approve_plan(plan_id)
