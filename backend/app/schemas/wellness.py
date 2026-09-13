"""Public Pet Wellness Readiness Check.

The rubric itself lives in `app.domain.wellness_scoring`; these shapes only
validate against it, matching how the directory schemas defer to
`app.domain.directory_taxonomy`.
"""
import re
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, field_validator, model_validator

from app.domain import wellness_scoring
from app.schemas.validators import validate_ph_phone

EMAIL_SHAPE = r"^[^\s@]+@[^\s@]+\.[^\s@]{2,}$"


class WellnessCheckCreate(BaseModel):
    """A submitted check.

    There is deliberately no `total_score` field. Pydantic drops unknown keys,
    so a client that posts its own score is silently overruled by the server's
    arithmetic rather than rejected -- which is the behaviour we want, and is
    covered by a test.
    """

    answers: dict[str, str]
    pet_name: str = Field(min_length=1, max_length=40)
    pet_type: str
    annual_spend_bracket: Optional[str] = Field(default=None, max_length=40)
    owner_name: str = Field(min_length=1, max_length=80)
    contact_email: Optional[str] = Field(default=None, max_length=254)
    contact_phone: Optional[str] = None
    consent_given: bool = False
    consent_text_version: Optional[str] = Field(default=None, max_length=40)
    source: str = wellness_scoring.WEBSITE_SOURCE
    client_submission_id: Optional[str] = Field(default=None, max_length=64)

    @field_validator("answers")
    @classmethod
    def answers_must_match_the_rubric(cls, v):
        return wellness_scoring.validate_answers(v)

    @field_validator("pet_type")
    @classmethod
    def pet_type_must_be_known(cls, v):
        if v not in wellness_scoring.PET_TYPES:
            raise ValueError(
                f"Pet type must be one of {', '.join(wellness_scoring.PET_TYPES)}"
            )
        return v

    @field_validator("annual_spend_bracket")
    @classmethod
    def spend_bracket_must_be_known(cls, v):
        if v in (None, ""):
            return None
        if v not in wellness_scoring.SPEND_BRACKETS:
            raise ValueError("Unknown annual spend bracket")
        return v

    @field_validator("source")
    @classmethod
    def source_must_be_known(cls, v):
        """Allowlist, not passthrough.

        `source` arrives from a public query string and lands in a cell of an
        .xlsx someone double-clicks, and Excel evaluates text beginning with an
        equals sign. Restricting it to the two strings we chose closes that.
        """
        if v not in wellness_scoring.SOURCES:
            raise ValueError("Unknown source")
        return v

    @field_validator("pet_name", "owner_name")
    @classmethod
    def names_must_not_be_only_whitespace(cls, v):
        cleaned = (v or "").strip()
        if not cleaned:
            raise ValueError("This field is required")
        return cleaned

    @field_validator("contact_email")
    @classmethod
    def email_must_look_like_one(cls, v):
        if v in (None, ""):
            return None
        cleaned = v.strip().lower()
        if not re.match(EMAIL_SHAPE, cleaned):
            raise ValueError("Enter a valid email address")
        return cleaned

    @field_validator("contact_phone")
    @classmethod
    def phone_must_be_a_ph_mobile(cls, v):
        return validate_ph_phone(v) or None

    @model_validator(mode="after")
    def one_contact_channel_is_required(self):
        """A reachable visitor is the point of collecting any of this.

        Enforced here as well as in the form so a direct call to this public
        endpoint cannot quietly add rows that nobody can follow up on.
        """
        if not self.contact_email and not self.contact_phone:
            raise ValueError("A mobile number or an email address is required")
        return self


class WellnessRoadmapStepOut(BaseModel):
    timeframe: str
    area: str
    title: str
    detail: str


class WellnessResultOut(BaseModel):
    """What the POST returns, so the client can reconcile its own arithmetic."""

    id: str
    total_score: int
    band: str
    band_reading: str
    area_scores: dict[str, int]
    strong_areas: list[str]
    areas_to_strengthen: list[str]
    roadmap: list[WellnessRoadmapStepOut]


class WellnessCheckOut(BaseModel):
    id: str
    answers: dict[str, str]
    area_scores: dict[str, int]
    total_score: int
    band: str
    pet_name: Optional[str] = None
    pet_type: str
    annual_spend_bracket: Optional[str] = None
    owner_name: Optional[str] = None
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None
    consent_given: bool
    source: str
    created_at: datetime

    model_config = {"from_attributes": True}
