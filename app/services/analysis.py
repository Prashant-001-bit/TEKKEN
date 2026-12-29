"""Evidence-grounded candidate analysis for imported HTTP captures."""

import re

from fastapi import HTTPException

from app.repositories import findings as finding_repository
from app.repositories import integrations as integration_repository
from app.repositories import programmes as programme_repository
from app.repositories import analysis as analysis_repository
from app.schemas.analysis import AnalysisResponse, BatchAnalysisResponse
from app.schemas.findings import FindingCreate


def _candidate(capture, title: str, vulnerability_type: str, description: str, impact: str, severity: str, confidence: str, signal: str):
    return FindingCreate(
        programme_id=capture.programme_id,
        title=title,
        asset=capture.asset,
        vulnerability_type=vulnerability_type,
        description=description,
        impact=impact,
        remediation="Verify the signal manually, confirm programme rules, and document a safe reproduction before changing the draft status.",
        severity=severity,
        confidence=confidence,
        status="draft",
        evidence=f"Imported Burp capture #{capture.id}. Signal observed: {signal}\n\n{capture.response[:9000]}",
    )


def analyze_capture(capture_id: int) -> AnalysisResponse:
    capture = integration_repository.get_burp_capture(capture_id)
    if capture is None:
        raise HTTPException(404, f"Burp capture {capture_id} was not found")
    if programme_repository.get_programme(capture.programme_id) is None:
        raise HTTPException(404, f"Programme {capture.programme_id} was not found")

    response = capture.response
    lower = response.casefold()
    candidates: list[FindingCreate] = []
    if capture.status_code >= 500 and any(token in lower for token in ("traceback", "stack trace", "exception", "debug")):
        candidates.append(_candidate(capture, "Potential verbose error disclosure", "Information disclosure", "The imported response contains an error-like diagnostic signal that may expose implementation details. This is a candidate requiring manual verification.", "Diagnostic details can help an attacker understand internal application behaviour.", "low", "medium", "5xx response with diagnostic keywords"))
    if "access-control-allow-origin: *" in lower and "access-control-allow-credentials: true" in lower:
        candidates.append(_candidate(capture, "Potential permissive CORS configuration", "CORS misconfiguration", "The imported response contains both a wildcard CORS origin and credential allowance. Confirm browser behaviour and programme impact before treating this as a vulnerability.", "A misconfiguration may expose authenticated responses to an unintended origin.", "medium", "medium", "wildcard origin with credential allowance"))
    if re.search(r"(?i)(password|secret|api[_-]?key|private[_-]?token)\s*[:=]", response):
        candidates.append(_candidate(capture, "Potential sensitive data exposure", "Sensitive data exposure", "The imported response appears to contain a sensitive-data label. Verify whether the value is real, authorised for exposure, and not a redacted test value.", "Exposed secrets or credentials could enable unauthorised access.", "high", "low", "sensitive-data label in captured response"))
    set_cookie_headers = re.findall(r"(?im)^set-cookie:\s*([^\r\n]+)", response)
    if set_cookie_headers and any(
        attribute not in cookie.casefold()
        for cookie in set_cookie_headers
        for attribute in ("secure", "httponly", "samesite")
    ):
        candidates.append(_candidate(capture, "Potential weak session cookie attributes", "Session security", "A Set-Cookie header appears to omit one or more defensive attributes. Confirm the cookie purpose and whether the missing attribute creates a real security impact.", "Weak cookie attributes can increase the impact of token theft or cross-site request behaviour.", "low", "medium", "Set-Cookie header missing Secure, HttpOnly, or SameSite"))
    if re.search(r"(?im)^(x-powered-by|server):\s*[^\r\n]*\b\d+\.\d+", response):
        candidates.append(_candidate(capture, "Potential technology version disclosure", "Information disclosure", "The response header exposes a product version. Confirm whether the version is materially sensitive under the programme policy; this is often informational.", "Version details can help an attacker select research paths, but do not by themselves prove a vulnerability.", "informational", "medium", "versioned Server or X-Powered-By response header"))
    if capture.url.casefold().startswith("https://") and re.search(r"(?i)(src|href)=['\"]http://", response):
        candidates.append(_candidate(capture, "Potential mixed-content reference", "Transport security", "An HTTPS response contains an HTTP resource reference. Confirm the exact browser behaviour and whether the resource is active content.", "Mixed content can weaken transport confidentiality or integrity when active resources are loaded over HTTP.", "low", "medium", "HTTP resource reference inside HTTPS response"))
    if re.search(r"(?i)<title>\s*index of /|index of /", response):
        candidates.append(_candidate(capture, "Potential directory listing exposure", "Information disclosure", "The response resembles a directory index. Confirm that the listing is reachable without unintended authorization and that the contents are sensitive.", "Directory listings can expose file names, backups, or implementation details.", "low", "medium", "directory-index marker in response"))
    existing = finding_repository.list_findings(programme_id=capture.programme_id)
    prefix = f"Imported Burp capture #{capture.id}."
    existing_titles = {item.title for item in existing if item.evidence.startswith(prefix)}
    created = [finding_repository.create_finding(item) for item in candidates if item.title not in existing_titles]
    message = "Candidates were created as drafts from stored capture content. Verify every candidate manually before triage or reporting."
    if not created and candidates:
        message = "This capture was already analysed; existing draft candidates were not duplicated. Verify them manually before triage or reporting."
    analysis_repository.create_run(
        programme_id=capture.programme_id,
        capture_id=capture.id,
        candidates_created=len(created),
        status="completed",
        message=message,
    )
    return AnalysisResponse(capture_id=capture.id, candidates=created, message=message)


def analyze_programme_captures(programme_id: int) -> BatchAnalysisResponse:
    programme = programme_repository.get_programme(programme_id)
    if programme is None:
        raise HTTPException(404, f"Programme {programme_id} was not found")
    captures = integration_repository.list_burp_captures(programme_id)
    results = [analyze_capture(capture.id) for capture in captures]
    candidates_created = sum(len(result.candidates) for result in results)
    message = "Stored Burp evidence was analyzed locally. New results are drafts and require manual verification before triage or reporting."
    analysis_repository.create_run(
        programme_id=programme_id,
        capture_id=None,
        candidates_created=candidates_created,
        status="completed",
        message=message,
    )
    return BatchAnalysisResponse(
        programme_id=programme_id,
        captures_analyzed=len(captures),
        candidates_created=candidates_created,
        message=message,
    )
