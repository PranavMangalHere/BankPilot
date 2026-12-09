from datetime import datetime

from pydantic import BaseModel, Field

from app.models import ApplicationStatus


class StatusChangeRequest(BaseModel):
    status: ApplicationStatus
    note: str | None = Field(default=None, max_length=500)


class StatusHistoryOut(BaseModel):
    from_status: ApplicationStatus
    to_status: ApplicationStatus
    changed_by: int
    note: str | None
    created_at: datetime


class ApplicationDetailOut(BaseModel):
    application_id: int
    application_code: str
    profile_id: int
    product_id: int | None
    product_name: str | None
    loan_amount_requested: float
    tenure_months_requested: int
    loan_purpose: str | None
    status: ApplicationStatus
    submitted_date: datetime | None
    created_at: datetime
    history: list[StatusHistoryOut]
