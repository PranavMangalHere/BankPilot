from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import Profile, User
from app.schemas.profile import ProfileCreate, ProfileOut, ProfileUpdate
from app.utils.db_helpers import get_profile_by_id, get_profile_by_user_id, save

router = APIRouter(prefix="/api/profiles", tags=["Profiles"])

_NOT_FOUND = HTTPException(status.HTTP_404_NOT_FOUND, "Profile not found")


def _already_exists() -> HTTPException:
    return HTTPException(status.HTTP_409_CONFLICT, "Profile already exists")


def _already_exists() -> HTTPException:
    return HTTPException(status.HTTP_409_CONFLICT, "Profile already exists")


@router.post("/create", response_model=ProfileOut, status_code=status.HTTP_201_CREATED)
def create_profile(
    body: ProfileCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if get_profile_by_user_id(db, current_user.user_id):
        raise _already_exists()
    # user_id always comes from the token, never from the client.
    try:
        return save(db, Profile(user_id=current_user.user_id, **body.model_dump()))
    except IntegrityError:  # lost a race with a concurrent create; unique(user_id)
        db.rollback()
        raise _already_exists()


# Declared before "/{profile_id}" so "me" is not parsed as an id.
@router.get("/me", response_model=ProfileOut)
def read_my_profile(
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    profile = get_profile_by_user_id(db, current_user.user_id)
    if profile is None:
        raise _NOT_FOUND
    return profile


@router.get("/{profile_id}", response_model=ProfileOut)
def read_profile(
    profile_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return _owned_profile(db, profile_id, current_user)


@router.put("/{profile_id}", response_model=ProfileOut)
def update_profile(
    profile_id: int,
    body: ProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = _owned_profile(db, profile_id, current_user)
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(profile, field, value)
    return save(db, profile)


def _owned_profile(db: Session, profile_id: int, user: User) -> Profile:
    """404 (not 403) for other users' profiles so ids can't be probed."""
    profile = get_profile_by_id(db, profile_id)
    if profile is None or profile.user_id != user.user_id:
        raise _NOT_FOUND
    return profile
