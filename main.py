from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncIterator

from fastapi import FastAPI, Response
from fastapi.responses import JSONResponse
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.database import init_db
from app.routers.programmes import router as programmes_router
from app.routers.recon import router as recon_router
from app.routers.findings import router as findings_router
from app.routers.evidence import router as evidence_router
from app.routers.severity import router as severity_router
from app.routers.reports import router as reports_router
from app.routers.audit import router as audit_router
from app.routers.assistant import router as assistant_router
from app.repositories.audit import record_event
from app.routers.transfer import router as transfer_router
from app.security import request_has_valid_api_key
from app.routers.automation import router as automation_router
from app.routers.integrations import router as integrations_router
from app.routers.analysis import router as analysis_router
from app.routers.scanning import router as scanning_router
from app.routers.scope_import import router as scope_import_router
from app.routers.research import router as research_router
from app.routers.toolbox import router as toolbox_router


WEB_ROOT = Path(__file__).resolve().parent / "app" / "web"


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    init_db()
    yield


def create_app() -> FastAPI:
    application = FastAPI(
        title="BugBounty AI",
        description="AI-assisted security research management platform",
        version="0.2.0",
        lifespan=lifespan,
    )

    @application.get("/")
    def home():
        return {
            "message": "Welcome to BugBounty AI",
            "status": "running",
            "dashboard": "/dashboard",
        }

    @application.get("/health")
    def health_check():
        return {
            "status": "healthy",
            "application": "BugBounty AI",
        }

    @application.get("/favicon.ico", include_in_schema=False)
    def favicon():
        return Response(status_code=204)

    @application.get("/dashboard", include_in_schema=False)
    def dashboard():
        return FileResponse(WEB_ROOT / "index.html")

    application.mount(
        "/static",
        StaticFiles(directory=WEB_ROOT / "static"),
        name="static",
    )

    application.include_router(programmes_router)
    application.include_router(recon_router)
    application.include_router(findings_router)
    application.include_router(evidence_router)
    application.include_router(severity_router)
    application.include_router(reports_router)
    application.include_router(audit_router)
    application.include_router(assistant_router)
    application.include_router(transfer_router)
    application.include_router(automation_router)
    application.include_router(integrations_router)
    application.include_router(analysis_router)
    application.include_router(scanning_router)
    application.include_router(scope_import_router)
    application.include_router(research_router)
    application.include_router(toolbox_router)

    @application.middleware("http")
    async def audit_mutations(request, call_next):
        response = await call_next(request)
        if request.method in {"POST", "PUT", "PATCH", "DELETE"} and not request.url.path.startswith("/audit"):
            parts = [part for part in request.url.path.split("/") if part]
            resource = parts[0] if parts else "root"
            resource_id = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else None
            record_event(request.method.lower(), resource, resource_id, request.method, request.url.path, response.status_code)
        return response

    @application.middleware("http")
    async def optional_api_key(request, call_next):
        protected = request.url.path.startswith(("/programmes", "/recon-results", "/findings", "/evidence", "/severity-assessments", "/reports", "/transfer", "/assistant", "/audit", "/automation", "/integrations", "/analysis", "/scan-jobs", "/scope-import", "/research-sessions", "/research-tasks", "/toolbox"))
        if protected and not request_has_valid_api_key(request.headers.get("authorization"), request.headers.get("x-api-key")):
            response = JSONResponse(status_code=401, content={"detail": "Valid API key required"})
        else:
            response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        return response
    return application


app = create_app()
# Keep both common Uvicorn targets valid for local development.
application = app
