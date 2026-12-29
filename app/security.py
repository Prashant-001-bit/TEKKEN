"""Optional local API-key protection for deployments that need it."""

import os
import secrets


def configured_api_key() -> str:
    return os.getenv("BUGBOUNTY_API_KEY", "").strip()


def request_has_valid_api_key(authorization: str | None, api_key: str | None) -> bool:
    expected = configured_api_key()
    if not expected:
        return True
    supplied = api_key or ""
    if authorization and authorization.lower().startswith("bearer "):
        supplied = authorization[7:].strip()
    return bool(supplied) and secrets.compare_digest(supplied, expected)
