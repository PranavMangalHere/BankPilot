from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models import ProfileStatus

_Name = Field(min_length=1, max_length=100)


class _ProfileFields(BaseModel):
    """Optional fields shared by create and update.

    Server-controlled columns (profile_status, profile_photo_url)
    are intentionally absent so clients cannot set them.
    """

    date_of_birth: date | None = None
    gender: str | None = Field(default=None, max_length=20)
    occupation: str | None = Field(default=None, max_length=100)
    annual_income: Decimal | None = Field(default=None, ge=0, max_digits=15, decimal_places=2)
    employment_type: str | None = Field(default=None, max_length=50)
    credit_score: int | None = Field(default=None, ge=300, le=900)


class ProfileCreate(_ProfileFields):
    first_name: str = _Name
    last_name: str = _Name


class ProfileUpdate(_ProfileFields):
    """PATCH body: only fields the client sends are applied."""

    first_name: str | None = Field(default=None, min_length=1, max_length=100)
    last_name: str | None = Field(default=None, min_length=1, max_length=100)

    @field_validator("first_name", "last_name")
    @classmethod
    def _not_null(cls, value: str | None) -> str:
        # Omitting a name is fine; explicitly nulling a required column is not.
        if value is None:
            raise ValueError("must not be null")
        return value


class ProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    profile_id: int
    user_id: int
    first_name: str
    last_name: str
    date_of_birth: date | None
    gender: str | None
    profile_photo_url: str | None
    occupation: str | None
    annual_income: Decimal | None
    credit_score: int | None
    employment_type: str | None
    profile_status: ProfileStatus
    created_at: datetime
    updated_at: datetime
