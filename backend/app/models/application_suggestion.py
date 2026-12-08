import enum
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import Enum, ForeignKey, Integer, Numeric, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.mixins import CreatedAtMixin

if TYPE_CHECKING:
    from app.models.loan_application import LoanApplication
    from app.models.loan_product import LoanProduct


class SuggestionConfidence(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    VERY_HIGH = "very_high"


class ApplicationSuggestion(CreatedAtMixin, Base):
    __tablename__ = "application_suggestions"

    suggestion_id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    application_id: Mapped[int] = mapped_column(
        ForeignKey("loan_applications.application_id")
    )
    product_id: Mapped[int | None] = mapped_column(ForeignKey("loan_products.product_id"))
    suggestion_text: Mapped[str] = mapped_column(Text)
    reasoning: Mapped[str] = mapped_column(Text)
    confidence_level: Mapped[SuggestionConfidence] = mapped_column(
        Enum(SuggestionConfidence)
    )
    confidence_score: Mapped[Decimal] = mapped_column(Numeric(5, 2))
    suggested_amount: Mapped[Decimal | None] = mapped_column(Numeric(15, 2))
    suggested_tenure: Mapped[int | None] = mapped_column(Integer)
    suggested_interest_rate: Mapped[Decimal | None] = mapped_column(Numeric(5, 2))

    application: Mapped["LoanApplication"] = relationship(back_populates="suggestions")
    product: Mapped["LoanProduct | None"] = relationship()
