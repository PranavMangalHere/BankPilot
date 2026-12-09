"""Shared FastAPI dependencies."""
from pathlib import Path

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import User
from app.models.user import UserType
from app.utils.auth import decode_access_token
from app.utils.db_helpers import get_user_by_id
from app.utils.file_storage import PhotoStorage

# auto_error=False so a missing header yields our 401 (not FastAPI's 403).
_bearer = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db),
) -> User:
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or missing credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if credentials is None:
        raise unauthorized
    user_id = decode_access_token(credentials.credentials)
    user = get_user_by_id(db, user_id) if user_id is not None else None
    if user is None or not user.is_active:
        raise unauthorized
    return user


def require_role(*roles: UserType):
    """Dependency that restricts access to specific user roles."""
    def _checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.user_type not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions",
            )
        return current_user
    return _checker


def get_photo_storage() -> PhotoStorage:
    return PhotoStorage(Path(settings.UPLOAD_DIR), settings.MAX_FILE_SIZE)
