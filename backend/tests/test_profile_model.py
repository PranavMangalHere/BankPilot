from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError

from app.models import Profile, ProfileStatus, User


@pytest.fixture
def user(db):
    u = User(email="a@b.com", phone="9990001111", password_hash="hash")
    db.add(u)
    db.commit()
    return u


def make_profile(**overrides) -> Profile:
    return Profile(**{"first_name": "Asha", "last_name": "Rao", **overrides})


def test_defaults_and_optional_fields(db, user):
    profile = make_profile(user_id=user.user_id, annual_income=Decimal("500000.50"))
    db.add(profile)
    db.commit()

    assert profile.profile_status == ProfileStatus.INCOMPLETE
    assert profile.annual_income == Decimal("500000.50")
    assert profile.credit_score is None
    assert profile.created_at is not None


def test_user_profile_relationship_both_ways(db, user):
    profile = make_profile()
    user.profile = profile
    db.commit()

    assert profile.user_id == user.user_id
    assert profile.user is user


def test_first_name_is_required(db, user):
    db.add(Profile(user_id=user.user_id, last_name="Rao"))
    with pytest.raises(IntegrityError):
        db.commit()


def test_user_cannot_have_two_profiles(db, user):
    db.add_all([make_profile(user_id=user.user_id), make_profile(user_id=user.user_id)])
    with pytest.raises(IntegrityError):
        db.commit()


def test_deleting_user_deletes_profile(db, user):
    user.profile = make_profile()
    db.commit()

    db.delete(user)
    db.commit()
    assert db.query(Profile).count() == 0
