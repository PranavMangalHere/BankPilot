# Phase 4: AI Integration (LangGraph + Claude)

**Duration:** 4-5 hours  
**Prerequisites:** Phase 3 Complete

## 🎯 Objectives
- Setup Claude API client
- Create LangGraph workflow
- Implement loan recommendation agent

## 📋 Tasks

### 4.1 Claude API Setup (30 mins)
```python
# backend/app/utils/claude_client.py
from anthropic import Anthropic
from app.config import settings

client = Anthropic(api_key=settings.CLAUDE_API_KEY)

def call_claude(prompt: str, max_tokens: int = 1024):
    response = client.messages.create(
        model="claude-opus-5-5",
        max_tokens=max_tokens,
        messages=[{"role": "user", "content": prompt}]
    )
    return response.content[0].text
```

### 4.2 LangGraph Agent State (60 mins)
```python
# backend/app/agents/loan_agent.py
from typing import TypedDict, List
from langgraph.graph import StateGraph, END

class LoanAgentState(TypedDict):
    user_id: int
    profile_data: dict
    loan_need: str
    loan_amount: float
    verified_income: float
    cibil_score: int
    filtered_products: List[dict]
    recommendations: List[dict]
    reasoning_trace: List[str]

# Node functions
def extract_customer_data(state: LoanAgentState):
    state["reasoning_trace"].append("Extracted customer profile")
    return state

def filter_products(state: LoanAgentState):
    # Filter based on amount, income
    state["reasoning_trace"].append("Filtered eligible products")
    return state

def score_eligibility(state: LoanAgentState):
    # Calculate eligibility scores
    state["reasoning_trace"].append("Calculated eligibility scores")
    return state

def generate_recommendations(state: LoanAgentState):
    # Call Claude for reasoning
    prompt = f"""
    Customer Profile:
    - Income: {state['verified_income']}
    - CIBIL: {state['cibil_score']}
    - Need: {state['loan_need']}
    
    Recommend top 3 loan products with reasoning.
    """
    
    recommendations = call_claude(prompt)
    state["recommendations"] = parse_recommendations(recommendations)
    return state
```

### 4.3 Build LangGraph Workflow (90 mins)
```python
# Create workflow
workflow = StateGraph(LoanAgentState)

# Add nodes
workflow.add_node("extract", extract_customer_data)
workflow.add_node("filter", filter_products)
workflow.add_node("score", score_eligibility)
workflow.add_node("recommend", generate_recommendations)

# Add edges
workflow.set_entry_point("extract")
workflow.add_edge("extract", "filter")
workflow.add_edge("filter", "score")
workflow.add_edge("score", "recommend")
workflow.add_edge("recommend", END)

# Compile
app = workflow.compile()
```

### 4.4 Loan Recommendation Endpoint (60 mins)
```python
# backend/app/routes/loans.py
from fastapi import APIRouter, Depends
from app.agents.loan_agent import app as agent_app

router = APIRouter(prefix="/api/loans", tags=["Loans"])

@router.post("/recommend")
def get_recommendations(
    user_id: int,
    loan_need: str,
    loan_amount: float,
    db: Session = Depends(get_db)
):
    # Get profile
    profile = db.query(Profile).filter(Profile.user_id == user_id).first()
    
    # Initialize state
    initial_state = {
        "user_id": user_id,
        "profile_data": profile.__dict__,
        "loan_need": loan_need,
        "loan_amount": loan_amount,
        "verified_income": profile.annual_income,
        "cibil_score": profile.credit_score or 700,
        "filtered_products": [],
        "recommendations": [],
        "reasoning_trace": []
    }
    
    # Run agent
    result = agent_app.invoke(initial_state)
    
    return {
        "recommendations": result["recommendations"],
        "reasoning": result["reasoning_trace"]
    }
```

## ✅ Success Criteria
- LangGraph workflow compiles
- POST `/api/loans/recommend` returns top 3 products
- Claude API called successfully
- Recommendations have reasoning

## 📝 Git Commit
```bash
git commit -m "Phase 4: AI integration with LangGraph + Claude"
```
