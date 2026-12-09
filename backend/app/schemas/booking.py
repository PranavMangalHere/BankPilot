from datetime import datetime

from pydantic import BaseModel, Field

from app.models.booking import BookingStatus


class BranchOut(BaseModel):
    branch_id: int
    branch_code: str
    name: str
    city: str
    address: str
    phone: str


class OfficerOut(BaseModel):
    officer_id: int
    full_name: str
    specialisation: list[str]
    branch_id: int


class SlotOut(BaseModel):
    slot_id: int
    officer_id: int
    starts_at: datetime
    duration_minutes: int


class BookingRequest(BaseModel):
    application_id: int = Field(gt=0, le=2_147_483_647)
    slot_id: int = Field(gt=0, le=2_147_483_647)


class BookingOut(BaseModel):
    booking_id: int
    application_id: int
    application_code: str
    loan_type: str
    slot_id: int
    officer_name: str
    branch_name: str
    starts_at: datetime
    duration_minutes: int
    status: BookingStatus
    created_at: datetime
    cancelled_at: datetime | None
