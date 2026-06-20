"""Pydantic v2 models for the Lead Management API."""

from __future__ import annotations

from pydantic import BaseModel, Field, field_validator

# Loose email check — keeps validation (422 on garbage) without pulling in the
# optional `email-validator` dependency, so requirements.txt stays as locked.
_EMAIL_RE = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


class LeadCreate(BaseModel):
    """Incoming payload to create a lead.

    name, company, phone, email are required; jobTitle/headcount/industry
    are optional and may be left blank for Enrich to fill later.
    """

    name: str = Field(..., min_length=1)
    company: str = Field(..., min_length=1)
    phone: str = Field(..., min_length=1)
    email: str = Field(..., pattern=_EMAIL_RE)
    jobTitle: str | None = None
    headcount: int | None = None
    industry: str | None = None

    @field_validator("headcount")
    @classmethod
    def _non_negative_headcount(cls, v: int | None) -> int | None:
        if v is not None and v < 0:
            raise ValueError("headcount must be >= 0")
        return v


class Lead(BaseModel):
    """Full lead model, including server-managed fields."""

    id: str
    name: str
    jobTitle: str | None = None
    phone: str
    company: str
    email: str
    callStatus: str = "NOT_CALLED"
    headcount: int | None = None
    industry: str | None = None
    enriched: bool = False


class BulkEnrichRequest(BaseModel):
    """Body for POST /leads/enrich."""

    leadIds: list[str] = Field(..., min_length=1)
