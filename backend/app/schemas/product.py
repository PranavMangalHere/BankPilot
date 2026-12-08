import json
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, field_validator

from app.models import LoanType


class ProductOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    product_id: int
    product_code: str
    product_name: str
    loan_type: LoanType
    description: str | None
    min_amount: Decimal
    max_amount: Decimal
    min_tenure_months: int
    max_tenure_months: int
    min_interest_rate: Decimal
    max_interest_rate: Decimal
    processing_fee: Decimal | None
    min_credit_score: int
    min_annual_income: Decimal | None
    collateral_required: bool
    documents_required: list[str]
    is_active: bool

    @field_validator("documents_required", mode="before")
    @classmethod
    def _parse_documents(cls, value: str | list[str] | None) -> list[str]:
        """The DB stores a JSON array as text."""
        if value is None:
            return []
        return json.loads(value) if isinstance(value, str) else value


class ProductListOut(BaseModel):
    count: int
    products: list[ProductOut]
