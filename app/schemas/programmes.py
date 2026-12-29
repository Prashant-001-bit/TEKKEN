"""Programme API schemas and input normalization."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


ProgrammeStatus = Literal["active", "paused", "archived"]


def _normalize_assets(value: list[str]) -> list[str]:
    normalized: list[str] = []
    seen: set[str] = set()

    for asset in value:
        cleaned = asset.strip()
        if not cleaned:
            raise ValueError("Assets cannot be empty or whitespace-only")
        key = cleaned.casefold()
        if key not in seen:
            normalized.append(cleaned)
            seen.add(key)

    return normalized


class ProgrammeBase(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str = Field(min_length=2, max_length=120)
    platform: str = Field(min_length=2, max_length=80)
    allowed_assets: list[str] = Field(min_length=1, max_length=500)
    excluded_assets: list[str] = Field(default_factory=list, max_length=500)
    automation_rules: str = Field(default="", max_length=4000)
    notes: str = Field(default="", max_length=10000)
    status: ProgrammeStatus = "active"

    @field_validator("allowed_assets", "excluded_assets")
    @classmethod
    def normalize_asset_values(cls, value: list[str]) -> list[str]:
        return _normalize_assets(value)

    @model_validator(mode="after")
    def validate_scope_relationships(self):
        allowed = {asset.casefold() for asset in self.allowed_assets}
        excluded = {asset.casefold() for asset in self.excluded_assets}
        overlap = sorted(allowed.intersection(excluded))
        if overlap:
            raise ValueError(
                "An asset cannot be both allowed and excluded: " + ", ".join(overlap)
            )
        return self


class ProgrammeCreate(ProgrammeBase):
    """Payload for creating a programme."""


class ProgrammeUpdate(BaseModel):
    """Partial payload for updating a programme."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str | None = Field(default=None, min_length=2, max_length=120)
    platform: str | None = Field(default=None, min_length=2, max_length=80)
    allowed_assets: list[str] | None = Field(default=None, min_length=1, max_length=500)
    excluded_assets: list[str] | None = Field(default=None, max_length=500)
    automation_rules: str | None = Field(default=None, max_length=4000)
    notes: str | None = Field(default=None, max_length=10000)
    status: ProgrammeStatus | None = None

    @field_validator("allowed_assets", "excluded_assets")
    @classmethod
    def normalize_asset_values(cls, value: list[str] | None) -> list[str] | None:
        return _normalize_assets(value) if value is not None else None


class ProgrammeRead(ProgrammeBase):
    id: int
    created_at: str
    updated_at: str


class ProgrammeMutationResponse(ProgrammeRead):
    message: str
