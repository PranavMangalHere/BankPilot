"""Unit tests for loan_limits.check_loan_limits (pure logic, no DB)."""
from decimal import Decimal

import pytest

from app.models import LoanType
from app.utils.loan_limits import ActiveLoan, check_loan_limits


def _active(loan_type: LoanType, amount: int) -> ActiveLoan:
    return ActiveLoan(loan_type=loan_type, amount=Decimal(amount))


class TestOnePerType:
    def test_same_type_blocked(self):
        result = check_loan_limits(
            LoanType.HOME, Decimal(1_000_000), Decimal(2_000_000),
            [_active(LoanType.HOME, 500_000)],
        )
        assert not result.allowed
        assert any("active home loan" in r for r in result.reasons)

    def test_different_type_allowed(self):
        result = check_loan_limits(
            LoanType.PERSONAL, Decimal(100_000), Decimal(2_000_000),
            [_active(LoanType.HOME, 500_000)],
        )
        assert result.allowed

    def test_no_active_loans_allowed(self):
        result = check_loan_limits(
            LoanType.HOME, Decimal(1_000_000), Decimal(2_000_000), [],
        )
        assert result.allowed


class TestExposureCap:
    def test_exactly_at_cap_allowed(self):
        income = Decimal(1_200_000)
        cap = income * 10  # 12,000,000
        existing = _active(LoanType.HOME, 10_000_000)
        result = check_loan_limits(
            LoanType.PERSONAL, Decimal(2_000_000), income, [existing],
        )
        assert result.allowed

    def test_one_rupee_over_cap_blocked(self):
        income = Decimal(1_200_000)
        existing = _active(LoanType.HOME, 10_000_000)
        result = check_loan_limits(
            LoanType.PERSONAL, Decimal(2_000_001), income, [existing],
        )
        assert not result.allowed
        assert any("exceeds" in r for r in result.reasons)

    def test_no_income_blocked(self):
        result = check_loan_limits(
            LoanType.PERSONAL, Decimal(100_000), None, [],
        )
        assert not result.allowed
        assert any("income" in r.lower() for r in result.reasons)


class TestActiveLoansList:
    def test_response_includes_active_loans(self):
        loans = [_active(LoanType.HOME, 500_000)]
        result = check_loan_limits(
            LoanType.HOME, Decimal(1_000_000), Decimal(2_000_000), loans,
        )
        assert result.active_loans == loans


class TestRejectedDoesNotBlock:
    def test_rejected_not_in_active(self):
        result = check_loan_limits(
            LoanType.HOME, Decimal(1_000_000), Decimal(2_000_000), [],
        )
        assert result.allowed


class TestDisbursedBlocks:
    def test_disbursed_same_type(self):
        result = check_loan_limits(
            LoanType.HOME, Decimal(1_000_000), Decimal(2_000_000),
            [_active(LoanType.HOME, 5_000_000)],
        )
        assert not result.allowed
