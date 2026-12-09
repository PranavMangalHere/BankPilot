from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import User
from app.schemas.auth import LoginRequest, SignupRequest, TokenResponse, UserOut
from app.utils.rate_limit import LOGIN, limit_by_ip
from app.utils.auth import create_access_token, hash_password, verify_password
from app.utils.db_helpers import get_user_by_email, save, user_exists

router = APIRouter(prefix="/api/auth", tags=["Auth"])


@router.post("/signup", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def signup(body: SignupRequest, db: Session = Depends(get_db)):
    if user_exists(db, body.email, body.phone):
        raise HTTPException(status.HTTP_409_CONFLICT, "Email or phone already registered")
    user = User(
        email=body.email,
        phone=body.phone,
        password_hash=hash_password(body.password),
    )
    return save(db, user)


@router.post(
    "/login",
    response_model=TokenResponse,
    dependencies=[Depends(limit_by_ip("login", LOGIN))],
)
def login(body: LoginRequest, db: Session = Depends(get_db)):
    user = get_user_by_email(db, body.email)
    # Same error for unknown email, wrong password and disabled account.
    if not (user and user.is_active and verify_password(body.password, user.password_hash)):
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "Invalid credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return TokenResponse(access_token=create_access_token(user.user_id))


@router.get("/me", response_model=UserOut)
def read_me(current_user: User = Depends(get_current_user)):
    return current_user
