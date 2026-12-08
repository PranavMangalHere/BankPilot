import enum
from decimal import Decimal

from sqlalchemy import Boolean, Enum, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models.mixins import CreatedAtMixin


class LoanType(str, enum.Enum):
    PERSONAL = "personal"
    HOME = "home"
    AUTO = "auto"
    BUSINESS = "business"
    EDUCATIONAL = "educational"


class LoanProduct(CreatedAtMixin, Base):
    __tablename__ = "loan_products"

    product_id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    product_code: Mapped[str] = mapped_column(String(50), unique=True)
    product_name: Mapped[str] = mapped_column(String(255))
    loan_type: Mapped[LoanType] = mapped_column(Enum(LoanType))
    description: Mapped[str | None] = mapped_column(Text)
    min_amount: Mapped[Decimal] = mapped_column(Numeric(15, 2))
    max_amount: Mapped[Decimal] = mapped_column(Numeric(15, 2))
    min_tenure_months: Mapped[int] = mapped_column(Integer)
    max_tenure_months: Mapped[int] = mapped_column(Integer)
    min_interest_rate: Mapped[Decimal] = mapped_column(Numeric(5, 2))
    max_interest_rate: Mapped[Decimal] = mapped_column(Numeric(5, 2))
    processing_fee: Mapped[Decimal | None] = mapped_column(Numeric(5, 2))
    min_credit_score: Mapped[int] = mapped_column(Integer, default=600)
    min_annual_income: Mapped[Decimal | None] = mapped_column(Numeric(15, 2))
    collateral_required: Mapped[bool] = mapped_column(Boolean, default=False)
    documents_required: Mapped[str | None] = mapped_column(Text)  # JSON array
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
