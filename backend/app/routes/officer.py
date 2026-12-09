from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.dependencies import require_role
from app.models import ApplicationStatus, LoanApplication, User
from app.models.status_history import StatusHistory
from app.models.user import UserType
from app.schemas.officer import ApplicationDetailOut, StatusChangeRequest, StatusHistoryOut
from app.utils.notifications import enqueue_transactional
from app.utils.status_transitions import can_transition

router = APIRouter(prefix="/api/officer", tags=["Officer"])


def _history_list(db: Session, application_id: int) -> list[StatusHistoryOut]:
    rows = db.scalars(
        select(StatusHistory)
        .where(StatusHistory.application_id == application_id)
        .order_by(StatusHistory.created_at)
    ).all()
    return [
        StatusHistoryOut(
            from_status=h.from_status,
            to_status=h.to_status,
            changed_by=h.changed_by,
            note=h.note,
            created_at=h.created_at,
        )
        for h in rows
    ]


def _to_detail(app: LoanApplication, db: Session) -> ApplicationDetailOut:
    return ApplicationDetailOut(
        application_id=app.application_id,
        application_code=app.application_code,
        profile_id=app.profile_id,
        product_id=app.product_id,
        product_name=app.product.product_name if app.product else None,
        loan_amount_requested=float(app.loan_amount_requested),
        tenure_months_requested=app.tenure_months_requested,
        loan_purpose=app.loan_purpose,
        status=app.status,
        submitted_date=app.submitted_date,
        created_at=app.created_at,
        history=_history_list(db, app.application_id),
    )


@router.get("/applications", response_model=list[ApplicationDetailOut])
def list_applications(
    status_filter: ApplicationStatus | None = Query(None, alias="status"),
    current_user: User = Depends(require_role(UserType.OFFICER, UserType.ADMIN)),
    db: Session = Depends(get_db),
):
    stmt = (
        select(LoanApplication)
        .options(joinedload(LoanApplication.product))
        .order_by(LoanApplication.created_at.desc())
    )
    if status_filter is not None:
        stmt = stmt.where(LoanApplication.status == status_filter)
    apps = db.scalars(stmt).unique().all()
    return [_to_detail(a, db) for a in apps]


@router.patch(
    "/applications/{application_id}/status",
    response_model=ApplicationDetailOut,
)
def change_application_status(
    application_id: int,
    body: StatusChangeRequest,
    current_user: User = Depends(require_role(UserType.OFFICER, UserType.ADMIN)),
    db: Session = Depends(get_db),
):
    application = db.scalars(
        select(LoanApplication)
        .options(joinedload(LoanApplication.product))
        .where(LoanApplication.application_id == application_id)
    ).first()
    if application is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Application not found")

    if not can_transition(application.status, body.status):
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"Cannot transition from {application.status.value} to {body.status.value}",
        )

    old_status = application.status
    application.status = body.status

    history = StatusHistory(
        application_id=application.application_id,
        from_status=old_status,
        to_status=body.status,
        changed_by=current_user.user_id,
        note=body.note,
    )
    db.add(history)

    customer_user_id = db.scalars(
        select(LoanApplication.profile_id)
        .where(LoanApplication.application_id == application_id)
    ).first()
    from app.models import Profile
    profile = db.get(Profile, customer_user_id)
    if profile is not None:
        enqueue_transactional(
            db,
            profile.user_id,
            "application_status_changed",
            "application_status_changed",
            {
                "application_code": application.application_code,
                "new_status": body.status.value,
            },
        )

    db.commit()
    db.refresh(application)
    return _to_detail(application, db)
