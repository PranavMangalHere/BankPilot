"""One-active-loan-per-type and total-exposure-cap enforcement."""
from dataclasses import dataclass
from decimal import Decimal

from app.models import ApplicationStatus, LoanType

ACTIVE_STATUSES = frozenset({
    ApplicationStatus.SUBMITTED,
    ApplicationStatus.UNDER_REVIEW,
    ApplicationStatus.APPROVED,
    ApplicationStatus.DISBURSED,
})


@dataclass(frozen=True)
class ActiveLoan:
    loan_type: LoanType
    amount: Decimal


@dataclass(frozen=True)
class LimitResult:
    allowed: bool
    reasons: list[str]
    active_loans: list[ActiveLoan]


def check_loan_limits(
    new_type: LoanType,
    new_amount: Decimal,
    annual_income: Decimal | None,
    active: list[ActiveLoan],
    exposure_multiple: int = 10,
) -> LimitResult:
    reasons: list[str] = []

    if any(a.loan_type == new_type for a in active):
        reasons.append(
            f"You already have an active {new_type.value} loan. "
            "Only one active loan per type is allowed."
        )

    if annual_income is None:
        reasons.append(
            "Annual income is required to check your borrowing limit. "
            "Please complete your profile."
        )
    else:
        cap = Decimal(exposure_multiple) * annual_income
        total_active = sum(a.amount for a in active)
        if total_active + new_amount > cap:
            reasons.append(
                f"Total exposure (existing {total_active:,.0f} + requested "
                f"{new_amount:,.0f} = {total_active + new_amount:,.0f}) exceeds "
                f"the limit of {cap:,.0f} ({exposure_multiple}x annual income)."
            )

    return LimitResult(
        allowed=len(reasons) == 0,
        reasons=reasons,
        active_loans=active,
    )
