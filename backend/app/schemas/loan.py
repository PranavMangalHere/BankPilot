from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field, field_validator

from app.models import ApplicationStatus


class RecommendRequest(BaseModel):
    loan_need: str = Field(min_length=1, max_length=500)
    loan_amount: float = Field(gt=0, le=1_000_000_000, allow_inf_nan=False)

    @field_validator("loan_need")
    @classmethod
    def _not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("must not be blank")
        return value


class RecommendationOut(BaseModel):
    product_id: int
    product_name: str
    loan_type: str
    interest_rate_range: list[float]
    eligibility_score: float
    credit_score_unverified: bool
    reasoning: str


class RecommendResponse(BaseModel):
    recommendations: list[RecommendationOut]
    reasoning: list[str]


class ApplyRequest(BaseModel):
    product_id: int = Field(gt=0, le=2_147_483_647)
    loan_amount: Decimal = Field(gt=0, max_digits=15, decimal_places=2)
    tenure_months: int = Field(gt=0, le=600)
    loan_purpose: str | None = Field(default=None, max_length=500)
    otp_challenge_id: int | None = Field(default=None, gt=0, le=2_147_483_647)


class OtpRequestBody(BaseModel):
    product_id: int = Field(gt=0, le=2_147_483_647)
    loan_amount: Decimal = Field(gt=0, max_digits=15, decimal_places=2)
    tenure_months: int = Field(gt=0, le=600)
    loan_purpose: str | None = Field(default=None, max_length=500)


class OtpRequestResponse(BaseModel):
    challenge_id: int
    phone_masked: str
    expires_in_seconds: int


class OtpVerifyBody(BaseModel):
    challenge_id: int = Field(gt=0, le=2_147_483_647)
    code: str = Field(pattern=r"^[0-9]{6}$")


class ApplicationOut(BaseModel):
    application_id: int
    application_code: str
    product_id: int | None
    product_name: str | None
    loan_amount_requested: Decimal
    tenure_months_requested: int
    loan_purpose: str | None
    status: ApplicationStatus
    submitted_date: datetime | None
    created_at: datetime


class StatusHistoryItemOut(BaseModel):
    from_status: ApplicationStatus
    to_status: ApplicationStatus
    note: str | None
    created_at: datetime


class ApplicationWithHistoryOut(ApplicationOut):
    history: list[StatusHistoryItemOut]


class ApplicationListResponse(BaseModel):
    applications: list[ApplicationOut]
