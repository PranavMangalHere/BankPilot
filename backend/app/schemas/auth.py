from datetime import datetime
from typing import Annotated

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
)

from app.models import UserType
from app.utils.auth import MAX_PASSWORD_BYTES

# Emails are case-insensitive: store and compare them lowercased.
NormalizedEmail = Annotated[EmailStr, AfterValidator(str.lower)]


class SignupRequest(BaseModel):
    email: NormalizedEmail
    phone: str = Field(pattern=r"^\+?[0-9]{7,15}$")
    password: str = Field(min_length=8)

    @field_validator("password")
    @classmethod
    def _bcrypt_length_limit(cls, value: str) -> str:
        if len(value.encode()) > MAX_PASSWORD_BYTES:
            raise ValueError(f"password must be at most {MAX_PASSWORD_BYTES} bytes")
        return value


class LoginRequest(BaseModel):
    # No length rules here: login must not leak the password policy.
    email: NormalizedEmail
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: int
    email: EmailStr
    phone: str
    user_type: UserType
    is_active: bool
    is_verified: bool
    created_at: datetime
