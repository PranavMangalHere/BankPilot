import enum
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.mixins import TimestampMixin

if TYPE_CHECKING:
    from app.models.application_suggestion import ApplicationSuggestion
    from app.models.loan_product import LoanProduct
    from app.models.profile import Profile


class ApplicationStatus(str, enum.Enum):
    DRAFT = "draft"
    SUBMITTED = "submitted"
    UNDER_REVIEW = "under_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    DISBURSED = "disbursed"


class LoanApplication(TimestampMixin, Base):
    __tablename__ = "loan_applications"

    application_id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    application_code: Mapped[str] = mapped_column(String(50), unique=True)
    profile_id: Mapped[int] = mapped_column(ForeignKey("profiles.profile_id"))
    product_id: Mapped[int | None] = mapped_column(ForeignKey("loan_products.product_id"))
    loan_amount_requested: Mapped[Decimal] = mapped_column(Numeric(15, 2))
    tenure_months_requested: Mapped[int] = mapped_column(Integer)
    loan_purpose: Mapped[str | None] = mapped_column(Text)
    status: Mapped[ApplicationStatus] = mapped_column(
        Enum(ApplicationStatus), default=ApplicationStatus.DRAFT
    )
    submitted_date: Mapped[datetime | None] = mapped_column(DateTime)

    profile: Mapped["Profile"] = relationship(back_populates="applications")
    product: Mapped["LoanProduct | None"] = relationship()
    suggestions: Mapped[list["ApplicationSuggestion"]] = relationship(
        back_populates="application"
    )
