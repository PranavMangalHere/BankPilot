import pytest
from sqlalchemy.exc import IntegrityError

from app.models import User, UserType


def make_user(**overrides) -> User:
    data = dict(email="a@b.com", phone="9990001111", password_hash="hash")
    return User(**{**data, **overrides})


def test_defaults_are_applied(db):
    user = make_user()
    db.add(user)
    db.commit()

    assert user.user_id is not None
    assert user.user_type == UserType.CUSTOMER
    assert user.is_active is True
    assert user.is_verified is False
    assert user.created_at is not None and user.updated_at is not None


def test_email_must_be_unique(db):
    db.add(make_user())
    db.commit()
    db.add(make_user(phone="9990002222"))
    with pytest.raises(IntegrityError):
        db.commit()


def test_phone_must_be_unique(db):
    db.add(make_user())
    db.commit()
    db.add(make_user(email="c@d.com"))
    with pytest.raises(IntegrityError):
        db.commit()


def test_updated_at_changes_on_update(db):
    user = make_user()
    db.add(user)
    db.commit()
    before = user.updated_at

    user.is_verified = True
    db.commit()
    assert user.updated_at > before
