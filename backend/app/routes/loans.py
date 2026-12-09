from datetime import UTC, datetime
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.agents.loan_agent import product_to_state, profile_to_state
from app.agents.loan_graph import get_loan_agent
from app.database import get_db
from app.dependencies import get_current_user
from app.models import ApplicationStatus, LoanApplication, LoanProduct, User
from app.models.notification import NotificationChannel
from app.models.status_history import StatusHistory
from app.schemas.loan import (
    ApplicationListResponse,
    ApplicationOut,
    ApplicationWithHistoryOut,
    ApplyRequest,
    OtpRequestBody,
    OtpRequestResponse,
    OtpVerifyBody,
    RecommendRequest,
    RecommendResponse,
    StatusHistoryItemOut,
)
from app.config import settings
from app.utils.loan_limits import ActiveLoan, check_loan_limits
from app.utils.loan_policy import REFUSAL_MESSAGE, prohibited_category
from app.utils.notifications import enqueue, enqueue_transactional
from app.utils.audit import record as audit
from app.utils.otp import check_challenge, create_challenge, hash_payload
from app.utils.rate_limit import OTP_REQUEST, RECOMMEND, limit_by_user
from app.utils.db_helpers import (
    get_active_applications_by_profile,
    get_all_active_products,
    get_applications_by_profile_id,
    get_product_by_id,
    get_profile_by_user_id,
    save,
)

router = APIRouter(prefix="/api/loans", tags=["Loans"])

_NO_PROFILE = HTTPException(status.HTTP_404_NOT_FOUND, "Create a profile first")


def _to_application_out(
    application: LoanApplication, product: LoanProduct | None
) -> ApplicationOut:
    return ApplicationOut(
        application_id=application.application_id,
        application_code=application.application_code,
        product_id=application.product_id,
        product_name=product.product_name if product else None,
        loan_amount_requested=application.loan_amount_requested,
        tenure_months_requested=application.tenure_months_requested,
        loan_purpose=application.loan_purpose,
        status=application.status,
        submitted_date=application.submitted_date,
        created_at=application.created_at,
    )


@router.post(
    "/recommend",
    response_model=RecommendResponse,
    dependencies=[Depends(limit_by_user("recommend", RECOMMEND))],
)
def recommend_loans(
    body: RecommendRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    agent=Depends(get_loan_agent),
):
    # The profile always belongs to the token's user, never a client-supplied id.
    profile = get_profile_by_user_id(db, current_user.user_id)
    if profile is None:
        raise _NO_PROFILE

    if prohibited_category(body.loan_need):
        return {"recommendations": [], "reasoning": [REFUSAL_MESSAGE]}

    result = agent.invoke(
        {
            "user_id": current_user.user_id,
            "profile_data": profile_to_state(profile),
            "loan_need": body.loan_need,
            "loan_amount": body.loan_amount,
            "available_products": [product_to_state(p) for p in get_all_active_products(db)],
        }
    )
    return {
        "recommendations": result["recommendations"],
        "reasoning": result["reasoning_trace"],
    }


def _validate_apply_payload(body, profile, db):
    """Shared validation for OTP request and apply. Returns product or raises."""
    if prohibited_category(body.loan_purpose):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, REFUSAL_MESSAGE)

    product = get_product_by_id(db, body.product_id)
    if product is None or not product.is_active:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Loan product not found")

    if not (product.min_amount <= body.loan_amount <= product.max_amount):
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            f"Amount must be between {product.min_amount} and {product.max_amount} "
            "for this product",
        )
    if not (product.min_tenure_months <= body.tenure_months <= product.max_tenure_months):
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            f"Tenure must be between {product.min_tenure_months} and "
            f"{product.max_tenure_months} months for this product",
        )

    active_apps = get_active_applications_by_profile(db, profile.profile_id)
    active_loans = [
        ActiveLoan(loan_type=a.product.loan_type, amount=a.loan_amount_requested)
        for a in active_apps if a.product
    ]
    limit_result = check_loan_limits(
        new_type=product.loan_type,
        new_amount=body.loan_amount,
        annual_income=profile.annual_income,
        active=active_loans,
        exposure_multiple=settings.MAX_EXPOSURE_TO_INCOME_MULTIPLE,
    )
    if not limit_result.allowed:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            detail={
                "message": "Loan limit reached",
                "reasons": limit_result.reasons,
                "active_loans": [
                    {"loan_type": a.loan_type.value, "amount": str(a.amount)}
                    for a in limit_result.active_loans
                ],
            },
        )
    return product


def _mask_phone(phone: str) -> str:
    return f"****{phone[-4:]}" if len(phone) >= 4 else "****"


def _apply_payload_dict(body) -> dict:
    return {
        "product_id": body.product_id,
        "loan_amount": str(body.loan_amount),
        "tenure_months": body.tenure_months,
        "loan_purpose": body.loan_purpose,
    }


@router.post(
    "/apply/otp",
    response_model=OtpRequestResponse,
    dependencies=[Depends(limit_by_user("otp_request", OTP_REQUEST))],
)
def request_otp(
    body: OtpRequestBody,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = get_profile_by_user_id(db, current_user.user_id)
    if profile is None:
        raise _NO_PROFILE

    _validate_apply_payload(body, profile, db)

    payload = _apply_payload_dict(body)
    challenge, code = create_challenge(db, current_user.user_id, payload)

    enqueue(db, current_user.user_id, "otp_sent", "otp_sent_in_app", {},
            NotificationChannel.IN_APP)
    enqueue(db, current_user.user_id, "otp_sent", "otp_sent_sms", {"code": code},
            NotificationChannel.SMS)
    db.flush()
    audit(db, current_user.user_id, "otp_request", "otp_challenge", challenge.challenge_id)
    db.commit()
    db.refresh(challenge)

    return OtpRequestResponse(
        challenge_id=challenge.challenge_id,
        phone_masked=_mask_phone(current_user.phone),
        expires_in_seconds=settings.OTP_EXPIRY_SECONDS,
    )


@router.post("/apply/otp/verify")
def verify_otp(
    body: OtpVerifyBody,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ok, error = check_challenge(db, body.challenge_id, current_user.user_id, body.code)
    if not ok:
        audit(db, current_user.user_id, "otp_verify", "otp_challenge", body.challenge_id,
              outcome="failure", commit=True)
        raise HTTPException(status.HTTP_400_BAD_REQUEST, error)
    audit(db, current_user.user_id, "otp_verify", "otp_challenge", body.challenge_id, commit=True)
    return {"status": "verified"}


@router.post("/apply", response_model=ApplicationOut, status_code=status.HTTP_201_CREATED)
def apply_for_loan(
    body: ApplyRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = get_profile_by_user_id(db, current_user.user_id)
    if profile is None:
        raise _NO_PROFILE

    # Validate OTP challenge first so "already used" or "not verified" errors
    # take priority over limit checks.
    challenge = None
    if settings.OTP_REQUIRED_FOR_APPLY and body.otp_challenge_id is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "OTP verification is required")
    if body.otp_challenge_id is not None:
        from app.models.otp_challenge import OtpChallenge
        challenge = db.get(OtpChallenge, body.otp_challenge_id)
        if challenge is None or challenge.user_id != current_user.user_id:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Challenge not found")
        if challenge.verified_at is None:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Challenge not verified")
        if challenge.used_at is not None:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Challenge already used")
        now = datetime.now(UTC)
        expires = challenge.expires_at
        if expires.tzinfo is None:
            expires = expires.replace(tzinfo=UTC)
        if now > expires:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Challenge expired")

        expected_hash = hash_payload(_apply_payload_dict(body))
        if challenge.payload_hash != expected_hash:
            raise HTTPException(status.HTTP_400_BAD_REQUEST,
                                "Payload changed since OTP was requested")

    product = _validate_apply_payload(body, profile, db)

    if challenge is not None:
        challenge.used_at = datetime.now(UTC)

    application = LoanApplication(
        application_code=f"APP-{uuid4().hex[:10].upper()}",
        profile_id=profile.profile_id,
        product_id=product.product_id,
        loan_amount_requested=body.loan_amount,
        tenure_months_requested=body.tenure_months,
        loan_purpose=body.loan_purpose,
        status=ApplicationStatus.SUBMITTED,
        submitted_date=datetime.now(UTC),
    )
    db.add(application)
    db.flush()
    audit(db, current_user.user_id, "loan_apply", "application", application.application_id)

    enqueue_transactional(
        db, current_user.user_id, "application_submitted",
        "application_submitted",
        {"application_code": application.application_code},
    )

    db.commit()
    db.refresh(application)
    return _to_application_out(application, product)


@router.get(
    "/applications/{application_id}",
    response_model=ApplicationWithHistoryOut,
)
def get_application_detail(
    application_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = get_profile_by_user_id(db, current_user.user_id)
    if profile is None:
        raise _NO_PROFILE

    application = db.scalars(
        select(LoanApplication)
        .options(joinedload(LoanApplication.product))
        .where(
            LoanApplication.application_id == application_id,
            LoanApplication.profile_id == profile.profile_id,
        )
    ).first()
    if application is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Application not found")

    history_rows = db.scalars(
        select(StatusHistory)
        .where(StatusHistory.application_id == application_id)
        .order_by(StatusHistory.created_at)
    ).all()

    out = _to_application_out(application, application.product)
    return ApplicationWithHistoryOut(
        **out.model_dump(),
        history=[
            StatusHistoryItemOut(
                from_status=h.from_status,
                to_status=h.to_status,
                note=h.note,
                created_at=h.created_at,
            )
            for h in history_rows
        ],
    )


@router.get("/applications", response_model=ApplicationListResponse)
def list_my_applications(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = get_profile_by_user_id(db, current_user.user_id)
    if profile is None:
        return {"applications": []}

    applications = get_applications_by_profile_id(db, profile.profile_id)
    return {
        "applications": [_to_application_out(a, a.product) for a in applications]
    }
