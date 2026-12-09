"""OTP generation, hashing and verification."""
import hashlib
import hmac
import json
import secrets
from datetime import UTC, datetime, timedelta

from sqlalchemy.orm import Session

from app.config import settings
from app.models.otp_challenge import OtpChallenge


def _hmac_key() -> bytes:
    key = settings.OTP_HMAC_KEY
    if key is None:
        if settings.ENVIRONMENT not in ("development", "testing"):
            raise RuntimeError("OTP_HMAC_KEY is required outside development")
        key = settings.JWT_SECRET_KEY
    return key.encode()


def generate_code() -> str:
    return f"{secrets.randbelow(10**6):06d}"


def hash_code(code: str) -> str:
    return hmac.new(_hmac_key(), code.encode(), hashlib.sha256).hexdigest()


def hash_payload(payload: dict) -> str:
    canonical = json.dumps(payload, sort_keys=True, default=str)
    return hashlib.sha256(canonical.encode()).hexdigest()


def verify_code(code: str, code_hash: str) -> bool:
    return hmac.compare_digest(hash_code(code), code_hash)


def create_challenge(
    db: Session,
    user_id: int,
    payload: dict,
    now: datetime | None = None,
) -> tuple[OtpChallenge, str]:
    if now is None:
        now = datetime.now(UTC)
    code = generate_code()
    challenge = OtpChallenge(
        user_id=user_id,
        purpose="loan_apply",
        code_hash=hash_code(code),
        payload_hash=hash_payload(payload),
        expires_at=now + timedelta(seconds=settings.OTP_EXPIRY_SECONDS),
    )
    db.add(challenge)
    return challenge, code


def check_challenge(
    db: Session,
    challenge_id: int,
    user_id: int,
    code: str,
    now: datetime | None = None,
) -> tuple[bool, str]:
    """Verify OTP code against challenge. Returns (success, error_message)."""
    if now is None:
        now = datetime.now(UTC)

    challenge = db.get(OtpChallenge, challenge_id)
    if challenge is None or challenge.user_id != user_id:
        return False, "Challenge not found"

    if challenge.used_at is not None:
        return False, "Challenge already used"

    expires = challenge.expires_at
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=UTC)
    if now > expires:
        return False, "Challenge expired"

    if challenge.attempts >= settings.OTP_MAX_ATTEMPTS:
        return False, "Too many attempts"

    if not verify_code(code, challenge.code_hash):
        challenge.attempts += 1
        db.commit()
        if challenge.attempts >= settings.OTP_MAX_ATTEMPTS:
            return False, "Too many attempts"
        return False, "Invalid code"

    challenge.verified_at = now
    db.commit()
    return True, ""
