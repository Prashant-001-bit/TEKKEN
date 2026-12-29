"""Explicitly approved, low-impact baseline HTTP checks."""

import json
import ipaddress
import urllib.error
import urllib.request
from urllib.parse import urlparse

from fastapi import HTTPException

from app.repositories import programmes as programme_repository
from app.repositories import scanning as scan_repository
from app.schemas.scanning import ScanJobCreate, ScanJobRead
from app.services.scope import is_asset_in_scope


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Keep the approved baseline request on the explicitly selected URL."""

    def redirect_request(self, request, fp, code, msg, headers, newurl):
        return None


def _reject_unsafe_host(hostname: str) -> None:
    normalized = hostname.rstrip(".").casefold()
    if normalized in {"localhost", "localhost.localdomain", "metadata.google.internal"}:
        raise HTTPException(422, "Baseline checks cannot target localhost or cloud metadata hosts")
    try:
        address = ipaddress.ip_address(normalized)
    except ValueError:
        return
    if address.is_loopback or address.is_private or address.is_link_local or address.is_reserved or address.is_unspecified or address.is_multicast:
        raise HTTPException(422, "Baseline checks cannot target loopback, private, link-local, reserved, or multicast addresses")


def create_job(payload: ScanJobCreate) -> ScanJobRead:
    programme = programme_repository.get_programme(payload.programme_id)
    if programme is None:
        raise HTTPException(404, f"Programme {payload.programme_id} was not found")
    parsed = urlparse(payload.asset if "://" in payload.asset else f"https://{payload.asset}")
    scope_asset = parsed.hostname or payload.asset
    if not is_asset_in_scope(payload.asset, programme.allowed_assets, programme.excluded_assets) and not is_asset_in_scope(scope_asset, programme.allowed_assets, programme.excluded_assets):
        raise HTTPException(422, "Scan asset is outside the programme's allowed scope or is explicitly excluded")
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise HTTPException(422, "Scan asset must be a valid HTTP or HTTPS host")
    if parsed.username or parsed.password:
        raise HTTPException(422, "Scan asset URLs cannot contain embedded credentials")
    _reject_unsafe_host(parsed.hostname or "")
    return scan_repository.create_job(payload)


def list_jobs(programme_id: int | None = None) -> list[ScanJobRead]:
    return scan_repository.list_jobs(programme_id)


def approve_job(job_id: int) -> ScanJobRead:
    job = scan_repository.get_job(job_id)
    if job is None:
        raise HTTPException(404, f"Scan job {job_id} was not found")
    if job.status != "planned":
        raise HTTPException(409, "Only planned scan jobs can be approved")
    return scan_repository.update_job(job_id, "approved")


def run_job(job_id: int) -> ScanJobRead:
    job = scan_repository.get_job(job_id)
    if job is None:
        raise HTTPException(404, f"Scan job {job_id} was not found")
    if job.status != "approved":
        raise HTTPException(409, "A scan job must be explicitly approved before execution")
    scan_repository.update_job(job_id, "running")
    target = job.asset if "://" in job.asset else f"https://{job.asset}"
    request = urllib.request.Request(target, method="GET", headers={"User-Agent": "BugBountyAI-baseline/1.0"})
    try:
        opener = urllib.request.build_opener(_NoRedirect)
        with opener.open(request, timeout=10) as response:
            headers = {key: value for key, value in response.headers.items() if key.lower() in {"content-type", "content-length", "server", "strict-transport-security", "content-security-policy", "x-frame-options"}}
            result = json.dumps({"status_code": response.status, "final_url": response.geturl(), "headers": headers})
        updated = scan_repository.update_job(job_id, "completed", result)
    except (urllib.error.URLError, TimeoutError, ValueError) as error:
        updated = scan_repository.update_job(job_id, "failed", f"Baseline check failed: {type(error).__name__}")
    if updated is None:
        raise HTTPException(404, f"Scan job {job_id} was not found")
    return updated
