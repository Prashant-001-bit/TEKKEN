"""Scope matching helpers shared by authorised research workflows."""


def asset_matches_scope(asset: str, scope_entry: str) -> bool:
    candidate = asset.strip().casefold().rstrip(".")
    entry = scope_entry.strip().casefold().rstrip(".")
    if entry.startswith("*."):
        base = entry[2:]
        return candidate == base or candidate.endswith("." + base)
    return candidate == entry


def is_asset_in_scope(asset: str, allowed_assets: list[str], excluded_assets: list[str]) -> bool:
    if any(asset_matches_scope(asset, excluded) for excluded in excluded_assets):
        return False
    return any(asset_matches_scope(asset, allowed) for allowed in allowed_assets)
