from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError

from app.models import (
    ApplicationSuggestion,
    LoanApplication,
    Profile,
    SuggestionConfidence,
    User,
)


@pytest.fixture
def application(db):
    user = User(email="a@b.com", phone="9990001111", password_hash="hash")
    profile = Profile(first_name="Asha", last_name="Rao")
    profile.applications.append(
        LoanApplication(
            application_code="APP-0001",
            loan_amount_requested=Decimal("200000"),
            tenure_months_requested=24,
        )
    )
    user.profiles.append(profile)
    db.add(user)
    db.commit()
    return profile.applications[0]


def make_suggestion(**overrides) -> ApplicationSuggestion:
    data = dict(
        suggestion_text="Consider a 36-month tenure",
        reasoning="Lower EMI fits income",
        confidence_level=SuggestionConfidence.HIGH,
        confidence_score=Decimal("87.50"),
    )
    return ApplicationSuggestion(**{**data, **overrides})


def test_optional_fields_default_to_none(db, application):
    s = make_suggestion()
    application.suggestions.append(s)
    db.commit()

    assert s.suggested_amount is None
    assert s.suggested_tenure is None
    assert s.suggested_interest_rate is None
    assert s.product is None
    assert s.confidence_score == Decimal("87.50")
    assert s.created_at is not None


def test_application_suggestions_relationship_both_ways(db, application):
    s = make_suggestion()
    application.suggestions.append(s)
    db.commit()

    assert s.application is application
    assert s.application_id == application.application_id


def test_application_is_required(db):
    db.add(make_suggestion())
    with pytest.raises(IntegrityError):
        db.commit()


def test_reasoning_is_required(db, application):
    db.add(make_suggestion(application_id=application.application_id, reasoning=None))
    with pytest.raises(IntegrityError):
        db.commit()
