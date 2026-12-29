"""Report generation routes."""

import re

from fastapi import APIRouter
from fastapi.responses import PlainTextResponse

from app.schemas.reports import FindingReport, ProgrammeReport
from app.services.reports import generate_finding_report, generate_programme_report

router = APIRouter(prefix="/reports", tags=["Reports"])


@router.get("/findings/{finding_id}", response_model=FindingReport)
def finding_report(finding_id: int) -> FindingReport:
    return generate_finding_report(finding_id)


@router.get("/programmes/{programme_id}", response_model=ProgrammeReport)
def programme_report(programme_id: int) -> ProgrammeReport:
    return generate_programme_report(programme_id)


def _download_name(value: str, fallback: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "-", value).strip("-.")
    return cleaned or fallback


@router.get("/findings/{finding_id}/markdown", response_class=PlainTextResponse)
def finding_markdown(finding_id: int) -> PlainTextResponse:
    report = generate_finding_report(finding_id)
    filename = _download_name(report.title, f"finding-{finding_id}")
    return PlainTextResponse(
        report.markdown,
        media_type="text/markdown",
        headers={"Content-Disposition": f'attachment; filename="{filename}.md"'},
    )


@router.get("/programmes/{programme_id}/markdown", response_class=PlainTextResponse)
def programme_markdown(programme_id: int) -> PlainTextResponse:
    report = generate_programme_report(programme_id)
    filename = _download_name(report.programme_name, f"programme-{programme_id}")
    return PlainTextResponse(
        report.markdown,
        media_type="text/markdown",
        headers={"Content-Disposition": f'attachment; filename="{filename}.md"'},
    )
