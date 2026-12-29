from fastapi import APIRouter, Query

from app.repositories import analysis as analysis_repository
from app.repositories import programmes as programme_repository
from app.schemas.analysis import AnalysisResponse, AnalysisRunRead, BatchAnalysisResponse
from app.services.analysis import analyze_capture, analyze_programme_captures

router = APIRouter(prefix="/analysis", tags=["AI-assisted analysis"])


@router.post("/burp-captures/{capture_id}", response_model=AnalysisResponse)
def analyze_burp_capture(capture_id: int) -> AnalysisResponse:
    return analyze_capture(capture_id)


@router.post("/programmes/{programme_id}", response_model=BatchAnalysisResponse)
def analyze_programme(programme_id: int) -> BatchAnalysisResponse:
    return analyze_programme_captures(programme_id)


@router.get("/runs", response_model=list[AnalysisRunRead])
def list_analysis_runs(programme_id: int | None = Query(default=None, gt=0)) -> list[AnalysisRunRead]:
    if programme_id is not None and programme_repository.get_programme(programme_id) is None:
        from fastapi import HTTPException
        raise HTTPException(404, f"Programme {programme_id} was not found")
    return analysis_repository.list_runs(programme_id)
