from pydantic import BaseModel, Field, field_validator


class RecommendRequest(BaseModel):
    loan_need: str = Field(min_length=1, max_length=500)
    loan_amount: float = Field(gt=0, le=1_000_000_000, allow_inf_nan=False)

    @field_validator("loan_need")
    @classmethod
    def _not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("must not be blank")
        return value


class RecommendationOut(BaseModel):
    product_id: int
    product_name: str
    loan_type: str
    interest_rate_range: list[float]
    eligibility_score: float
    credit_score_unverified: bool
    reasoning: str


class RecommendResponse(BaseModel):
    recommendations: list[RecommendationOut]
    reasoning: list[str]
