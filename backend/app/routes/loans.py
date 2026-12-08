from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.agents.loan_agent import product_to_state, profile_to_state
from app.agents.loan_graph import get_loan_agent
from app.database import get_db
from app.dependencies import get_current_user
from app.models import User
from app.schemas.loan import RecommendRequest, RecommendResponse
from app.utils.db_helpers import get_all_active_products, get_profile_by_user_id

router = APIRouter(prefix="/api/loans", tags=["Loans"])


@router.post("/recommend", response_model=RecommendResponse)
def recommend_loans(
    body: RecommendRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    agent=Depends(get_loan_agent),
):
    # The profile always belongs to the token's user, never a client-supplied id.
    profile = get_profile_by_user_id(db, current_user.user_id)
    if profile is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Create a profile first")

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
