import re

from fastapi import HTTPException

from app.repositories import integrations as integration_repository
from app.repositories import programmes as programme_repository
from app.repositories import research as research_repository
from app.schemas.integrations import BurpCaptureCreate, BurpCaptureRead
from app.services.scope import is_asset_in_scope


SECRET_HEADER = re.compile(r"(?im)^(authorization|proxy-authorization|cookie|set-cookie|x-api-key):.*$", re.MULTILINE)


def redact_headers(value: str) -> str:
    return SECRET_HEADER.sub(lambda match: f"{match.group(1)}: [REDACTED]", value)


def import_burp_capture(payload: BurpCaptureCreate) -> BurpCaptureRead:
    programme = programme_repository.get_programme(payload.programme_id)
    if programme is None:
        raise HTTPException(404, f"Programme {payload.programme_id} was not found")
    if not is_asset_in_scope(payload.asset, programme.allowed_assets, programme.excluded_assets):
        raise HTTPException(422, "Burp capture is outside the programme's allowed scope or is explicitly excluded")
    if payload.session_id is not None:
        session = research_repository.get_session(payload.session_id)
        if session is None:
            raise HTTPException(404, f"Research session {payload.session_id} was not found")
        if session.programme_id != payload.programme_id:
            raise HTTPException(422, "Burp capture session must belong to the selected programme")
        if session.asset and session.asset.casefold() != payload.asset.casefold():
            raise HTTPException(422, "Burp capture asset must match the linked research session asset")
    return integration_repository.create_burp_capture(payload, redact_headers(payload.request), redact_headers(payload.response))


def list_burp_captures(programme_id: int | None = None, limit: int | None = None, offset: int = 0) -> list[BurpCaptureRead]:
    if programme_id is not None and programme_repository.get_programme(programme_id) is None:
        raise HTTPException(404, f"Programme {programme_id} was not found")
    return integration_repository.list_burp_captures(programme_id, limit, offset)
