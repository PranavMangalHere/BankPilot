# BankPilot Backend Architecture - Python + FastAPI + SQLAlchemy + LangGraph

**See the detailed output from the backend architecture planning agent above for complete UML diagrams, LangGraph workflow, models, and integration flows.**

## Quick Reference

### Tech Stack
- **Framework**: Python 3.10+ with FastAPI
- **Server**: Uvicorn (ASGI)
- **Database**: SQLite (SQLAlchemy ORM)
- **AI/Agents**: LangChain + LangGraph + Claude API
- **Validation**: Pydantic
- **Document Processing**: Python Vision, OCR
- **Authentication**: JWT + PassLib

### Folder Structure Summary
```
backend/
├── app/
│   ├── main.py                    (FastAPI app + middleware)
│   ├── config.py                  (Settings from .env)
│   ├── database.py                (SQLAlchemy setup)
│   ├── models/                    (ORM models: User, Profile, LoanApplication)
│   ├── schemas/                   (Pydantic request/response models)
│   ├── routes/                    (FastAPI routes: /auth, /profiles, /loans)
│   ├── services/                  (Business logic: ProfileService, LoanService)
│   ├── agents/                    (LangGraph workflows & tools)
│   ├── utils/                     (Helpers: auth, files, validation)
│   └── dependencies.py            (Dependency injection)
├── uploads/                       (Photo & document storage)
├── tests/                         (Unit & integration tests)
├── migrations/                    (Alembic database migrations)
├── requirements.txt               (Dependencies)
├── .env.example                   (Environment variables template)
└── README.md                      (Documentation)
```

### Database Models (13 tables)
1. **User** - Authentication & profile types
2. **Profile** - Customer personal details & photo
3. **Branch** - Bank branch locations & hours
4. **Officer** - Loan officers & relationship managers
5. **LoanProduct** - Available loan products database
6. **LoanApplication** - Submitted applications (core entity)
7. **ApplicationSuggestion** - AI-generated recommendations
8. **ApplicationHistory** - Status change tracking
9. **Document** - Uploaded documents with AI analysis
10. **ApplicationConsent** - Data sharing consents
11. **ProductSpecialization** - Officer-Product mapping (N:M)
12. **OfficerAvailability** - Consultation slots
13. **ConsultationBooking** - Booked consultations

### FastAPI Routes
```
/auth/
  POST   /register
  POST   /login
  POST   /verify-mfa
  POST   /refresh-token

/profiles/
  GET    /{profile_id}
  POST   /create
  PUT    /{profile_id}
  POST   /{profile_id}/photo (file upload)

/loans/recommend/
  POST   / (run recommendation agent)
  GET    /{request_id}

/loans/apply/
  POST   / (submit application)
  GET    /applications/{app_id}
  GET    /applications (list user's apps)
  PUT    /applications/{app_id}/status

/documents/
  POST   /upload
  GET    /{doc_id}
  POST   /{doc_id}/verify

/officers/
  GET    / (list all)
  GET    /{officer_id}
  GET    /search (by specialization, location)

/consultations/
  POST   /book
  GET    /{user_id} (list bookings)
  GET    /{officer_id}/slots (available slots)
  PUT    /{booking_id}/cancel
  POST   /{booking_id}/feedback

/notifications/
  GET    /{user_id}
  PUT    /{notification_id}/read
  GET    /unread/{user_id}
```

### LangGraph Workflow (Loan Recommendation Agent)

**8 Sequential + 2 Parallel Nodes:**

1. **extract_customer_data_node** → Load user profile from DB
2. **analyze_documents_node** → Vision AI extracts income, ID details
3. **analyze_photo_node** → Claude Vision extracts age, expressions
4. **verify_income_node** (parallel) → Cross-validate income documents
5. **fetch_credit_score_node** (parallel) → Get CIBIL score from API
6. **filter_products_node** → Query eligible loan products
7. **score_eligibility_node** → Calculate fit score (0-100)
8. **rank_recommendations_node** → Sort & prepare final recommendations

**Decision Points:**
- `has_critical_error()` → Route to error handler if data missing
- `has_eligible_products()` → If no products match, suggest alternatives
- `confidence_sufficient()` → Flag for officer review if low confidence

### Agent State Management

```python
class LoanRecommendationState(TypedDict):
    # Inputs
    user_id: str
    profile_id: str
    customer_profile: dict
    loan_need_description: str
    upload_document_paths: List[str]
    customer_photo_path: str
    
    # Processing
    extracted_document_data: dict
    verified_income: float
    cibil_score: int
    
    # Outputs
    ranked_recommendations: List[dict]  # Top 3-5 products
    reasoning_trace: List[str]          # Decision log
    
    # Metadata
    processing_time_ms: int
    confidence_level: str               # high/medium/low
    has_critical_error: bool
```

### Services Layer

**ProfileService**
- `create_profile(data)` - Create new profile
- `get_profile(profile_id)` - Fetch profile
- `update_profile(profile_id, data)` - Update profile
- `save_photo(profile_id, file)` - Upload & store photo

**LoanService**
- `run_recommendation_agent(state)` - Execute LangGraph workflow
- `analyze_customer_profile(user_id)` - Collect customer data
- `get_eligible_products(filters)` - Query product DB

**DocumentService**
- `save_document(app_id, file)` - Store document
- `analyze_document(doc_path)` - Vision AI analysis
- `extract_document_data(doc_path, doc_type)` - OCR + data extraction

**OfficerService**
- `list_officers()` - All officers
- `filter_by_specialization(product_type)` - By loan type
- `filter_by_location(latitude, longitude)` - Nearby branches
- `check_availability(officer_id, date)` - Slots

**ConsultationService**
- `book_consultation(request)` - Create booking
- `get_available_slots(officer_id, date_range)` - Query slots
- `cancel_consultation(booking_id)` - Cancel booking
- `provide_feedback(booking_id, rating, text)` - Save feedback

**NotificationService**
- `send_notification(user_id, type, message)` - Dispatch notification
- `schedule_proactive_alerts()` - EMI reminders, KYC renewal alerts
- `get_notifications(user_id, filters)` - Fetch notification history

### Request/Response Examples

**POST /loans/recommend**
```json
Request:
{
  "user_id": "usr_123",
  "profile_id": "prof_456",
  "loan_need": "Home renovation",
  "loan_amount_needed": 500000,
  "documents": [file objects],
  "customer_photo": file object
}

Response:
{
  "request_id": "req_789",
  "customer_name": "Aisha",
  "customer_cibil": 735,
  "verified_income": 720000,
  "recommendations": [
    {
      "rank": 1,
      "product_name": "BankPilot Home Loan",
      "interest_rate": 7.2,
      "monthly_emi": 23540,
      "eligibility_score": 85,
      "approval_probability": 0.82,
      "reasoning": "Excellent income-to-loan ratio...",
      "next_steps": ["Upload property doc", "Branch visit"]
    }
  ],
  "processing_time_ms": 2340,
  "confidence_level": "high"
}
```

### Key Design Decisions

1. **LangGraph for Workflow Orchestration**: Multi-step reasoning with state management
2. **Claude Vision API**: Direct photo/document analysis without intermediate steps
3. **Confidence Scoring**: Document quality affects all downstream eligibility
4. **Conservative Defaults**: Use lowest income when data conflicts
5. **Soft Deletes**: Keep audit trail via `deleted_at` field
6. **Async Everywhere**: All I/O operations are async for concurrency
7. **Tool-Based Agent**: LangGraph tools for reusability & testability
8. **Error Recovery**: Non-blocking errors (document unreadable) continue workflow
9. **Database Indexing**: Composite indexes on frequently-queried fields
10. **PII Encryption**: Sensitive fields (phone, PAN) encrypted in DB

### Critical Files for Implementation

1. **app/agents/loan_recommendation_agent.py** - LangGraph workflow definition
2. **app/models/__init__.py** - SQLAlchemy ORM models (all 13 tables)
3. **app/services/loan_service.py** - Loan recommendation business logic
4. **app/routes/loans_recommend.py** - FastAPI endpoint triggering agent
5. **app/main.py** - FastAPI app factory & middleware
6. **app/agents/tools.py** - LangGraph tool definitions
7. **app/schemas/loan.py** - Pydantic request/response models
8. **requirements.txt** - Python dependencies
9. **app/database.py** - SQLAlchemy setup & session management

### Environment Variables (.env)
```
DATABASE_URL=sqlite:///./bankpilot.db
CLAUDE_API_KEY=sk-...
JWT_SECRET_KEY=your-secret-key-here
UPLOAD_DIR=./uploads
CIBIL_API_URL=https://api.cibil.com
CIBIL_API_KEY=...
LOG_LEVEL=INFO
```

### Integration Pattern: Request → Response

1. Frontend POSTs to `/loans/recommend` with documents + photo
2. Route handler validates & saves files
3. LoanService initializes LangGraph state
4. Agent executes: extract → analyze → verify → filter → score → rank
5. Recommendations stored in DB
6. Response schema formatted with top 3-5 products + reasoning
7. Frontend displays ranked cards + allows user to apply

### Deployment Architecture

**Local Development:**
- FastAPI dev server: `uvicorn app.main:app --reload` (port 8000)
- SQLite at `./bankpilot.db`
- File uploads at `./uploads/`
- API docs at `http://localhost:8000/docs`

**Production:**
- Backend: Railway/Render (Docker container)
- Database: Upgrade to PostgreSQL
- File Storage: AWS S3 or Supabase Storage
- API Keys: GitHub Secrets
- Logging: Datadog or LogRocket

### Testing Strategy

**Unit Tests** (pytest):
- Database models & migrations
- Pydantic schema validation
- Service methods (ProfileService, LoanService)
- LangGraph node functions
- Utility functions (validators, calculators)

**Integration Tests**:
- Full API endpoints with test database
- LangGraph workflow end-to-end
- Document upload & analysis
- Officer filtering & availability

**E2E Tests** (Playwright):
- Complete user journey: Profile → Loan App → Recommendations
- Real-time dashboard updates
- Error scenarios
