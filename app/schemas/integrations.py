from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


CaptureReviewStatus = Literal["unreviewed", "reviewed", "rejected"]


class BurpCaptureCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    programme_id: int = Field(gt=0)
    session_id: int | None = Field(default=None, gt=0)
    asset: str = Field(min_length=1, max_length=255)
    method: str = Field(min_length=1, max_length=12)
    url: str = Field(min_length=8, max_length=2048)
    status_code: int = Field(ge=100, le=599)
    request: str = Field(min_length=10, max_length=50000)
    response: str = Field(min_length=10, max_length=100000)
    notes: str = Field(default="", max_length=5000)

    @field_validator("asset", "method", "url", "request", "response")
    @classmethod
    def reject_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("This value cannot be blank")
        return value


class BurpCaptureRead(BurpCaptureCreate):
    id: int
    review_status: CaptureReviewStatus
    created_at: str
    updated_at: str
