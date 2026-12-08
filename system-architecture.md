# BankPilot - System Architecture Overview

## High-Level System Diagram

```
┌──────────────────────────────────────────────────────────────────┐
│                     WEB BROWSER / CLIENT                         │
└──────────────────────────────────────────────────────────────────┘
                             ↓ HTTP/REST ↓
┌──────────────────────────────────────────────────────────────────┐
│                    FRONTEND (React + Vite)                       │
│  ┌────────────────────────────────────────────────────────────┐  │
│  │  Pages: Home, Profile, LoanApp, Dashboard                │  │
│  │  Components: Forms, Cards, Navigation                    │  │
│  │  State: Context API for user & app state                 │  │
│  │  Services: API client for backend calls                  │  │
│  └────────────────────────────────────────────────────────────┘  │
└──────────────────────────────────────────────────────────────────┘
                             ↓ API Calls ↓
┌──────────────────────────────────────────────────────────────────┐
│                    BACKEND (Python + FastAPI)                    │
│  ┌────────────────────────────────────────────────────────────┐  │
│  │  Routes Layer:                                            │  │
│  │  ├─ POST /api/profiles/create                           │  │
│  │  ├─ POST /api/loans/apply                               │  │
│  │  ├─ GET /api/loans/suggestions/{app_id}                │  │
│  │  ├─ POST /api/upload (file uploads)                     │  │
│  │  └─ GET /api/dashboard                                 │  │
│  │                                                           │  │
│  │  Services Layer:                                         │  │
│  │  ├─ ProfileService (CRUD for profiles)                  │  │
│  │  ├─ LoanService (CRUD for applications)                 │  │
│  │  ├─ FileService (handle file uploads)                   │  │
│  │  └─ LoanRecommendationService                           │  │
│  │                                                           │  │
│  │  Agents Layer (LangChain + LangGraph):                   │  │
│  │  └─ LoanRecommendationAgent (multi-step AI workflow)     │  │
│  │                                                           │  │
│  │  Database Layer:                                         │  │
│  │  └─ SQLAlchemy ORM models                               │  │
│  └────────────────────────────────────────────────────────────┘  │
└──────────────────────────────────────────────────────────────────┘
                    ↓                              ↓
        ┌─────────────────────┐      ┌──────────────────────┐
        │  SQLite Database    │      │  Local File Storage  │
        │  (users, profiles,  │      │  (/uploads folder)   │
        │   applications,     │      │  - Customer photos   │
        │   suggestions)      │      │  - Documents         │
        └─────────────────────┘      └──────────────────────┘
```

## Component Interaction Flow

### User Journey: Create Profile → Apply for Loan → Get Suggestions

```
┌─────────────────────────────────────────────────────────────────┐
│ 1. PROFILE CREATION FLOW                                        │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  Frontend (ProfileForm)                                         │
│  ├─ User enters: Name, Occupation, Income Level                │
│  ├─ User uploads: Photo                                        │
│  └─ Submits form                                               │
│                      ↓                                          │
│  Backend (ProfileRoute)                                         │
│  ├─ POST /api/profiles/create                                 │
│  ├─ Receives: name, occupation, photo file                     │
│  ├─ ProfileService.create_profile()                            │
│  │  ├─ Save photo to /uploads/{user_id}/photo.jpg             │
│  │  ├─ Create Profile record in DB                             │
│  │  └─ Return profile with photo URL                           │
│  └─ Store profile_id in frontend state                         │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│ 2. LOAN APPLICATION FLOW                                        │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  Frontend (LoanApplicationForm)                                 │
│  ├─ User enters: Financial Need, Desired Amount, Duration       │
│  └─ Submits form                                               │
│                      ↓                                          │
│  Backend (LoanRoute)                                            │
│  ├─ POST /api/loans/apply                                      │
│  ├─ Receives: user_id, financial_need, amount, duration        │
│  ├─ LoanService.create_application()                            │
│  │  ├─ Create LoanApplication record in DB                      │
│  │  └─ Store status as "PENDING"                               │
│  └─ Trigger AI recommendation workflow (async)                 │
│                      ↓                                          │
│  LangGraph Agent (LoanRecommendationAgent)                      │
│  ├─ Node 1: Fetch user profile from DB                         │
│  ├─ Node 2: Analyze customer eligibility                        │
│  ├─ Node 3: Call Claude API to reason about products           │
│  ├─ Node 4: Rank suggestions by fit                            │
│  └─ Node 5: Store suggestions in DB                            │
│                      ↓                                          │
│  Frontend (SuggestionsDisplay)                                  │
│  ├─ GET /api/loans/suggestions/{app_id}                        │
│  └─ Display ranked loan products with details                  │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

## Data Flow: Detailed Loan Recommendation

```
LoanRecommendationAgent (LangGraph Workflow)
│
├─ INPUT STATE:
│  ├─ user_id: str
│  ├─ profile_data: Profile
│  ├─ application_data: LoanApplication
│  └─ available_products: List[LoanProduct]
│
├─ NODE 1: Extract Customer Profile
│  ├─ Query: User → Profile
│  ├─ Extract: name, occupation, income, photo
│  └─ Update state: customer_profile = {...}
│
├─ NODE 2: Calculate Eligibility Scores
│  ├─ Income analysis
│  ├─ Loan type matching
│  ├─ Risk assessment
│  └─ Update state: eligibility_scores = {...}
│
├─ NODE 3: Call Claude API for Reasoning
│  ├─ Build prompt with:
│  │  ├─ Customer profile
│  │  ├─ Financial need
│  │  ├─ Eligibility scores
│  │  └─ Available products
│  ├─ Call: claude_client.messages.create()
│  ├─ Receive: reasoned recommendations
│  └─ Update state: ai_recommendations = {...}
│
├─ NODE 4: Rank & Enrich Suggestions
│  ├─ Sort by eligibility & fit
│  ├─ Add details: rates, documents, timeline
│  ├─ Add reasoning explanation
│  └─ Update state: final_suggestions = [...3 products]
│
├─ NODE 5: Persist to Database
│  ├─ Create ApplicationSuggestion records
│  ├─ Update application status to "SUGGESTIONS_READY"
│  └─ Update state: suggestions_saved = True
│
└─ OUTPUT STATE:
   └─ suggestions: List[ApplicationSuggestion] ✅
```

## API Endpoints Overview

```
Authentication & Profile Management:
  POST   /api/auth/login              - User login
  POST   /api/auth/logout             - User logout
  POST   /api/profiles/create         - Create new profile
  GET    /api/profiles/{profile_id}   - Get profile details
  PUT    /api/profiles/{profile_id}   - Update profile

Loan Applications:
  POST   /api/loans/apply             - Submit loan application
  GET    /api/loans/applications      - List user applications
  GET    /api/loans/applications/{id} - Get application details
  GET    /api/loans/suggestions/{id}  - Get AI suggestions

File Management:
  POST   /api/upload                  - Upload photo/document

Dashboard:
  GET    /api/dashboard               - Get dashboard data
  GET    /api/dashboard/applications  - Application history
  GET    /api/dashboard/profile       - User profile summary
```

## Data Models Summary

```
User
├─ id: int (PK)
├─ email: str
├─ password_hash: str
├─ created_at: datetime
└─ profiles: List[Profile]

Profile
├─ id: int (PK)
├─ user_id: int (FK)
├─ full_name: str
├─ occupation: str
├─ income_level: str
├─ photo_url: str
└─ applications: List[LoanApplication]

LoanApplication
├─ id: int (PK)
├─ user_id: int (FK)
├─ profile_id: int (FK)
├─ financial_need: str
├─ desired_amount: float
├─ duration_months: int
├─ status: enum (PENDING, SUGGESTIONS_READY, SUBMITTED, etc.)
├─ created_at: datetime
└─ suggestions: List[ApplicationSuggestion]

ApplicationSuggestion
├─ id: int (PK)
├─ application_id: int (FK)
├─ product_id: int (FK)
├─ eligibility_score: float
├─ reasoning: str
├─ recommended_at: datetime
└─ product: LoanProduct

LoanProduct
├─ id: int (PK)
├─ name: str (Personal Loan, Home Loan, etc.)
├─ description: str
├─ min_amount: float
├─ max_amount: float
├─ interest_rate_min: float
├─ interest_rate_max: float
├─ tenure_months_min: int
├─ tenure_months_max: int
├─ required_documents: List[str]
└─ eligibility_criteria: str
```

## Technology Stack Mapping

```
Tier              Technology              Purpose
─────────────────────────────────────────────────────
Frontend          React + Vite            UI & user interactions
                  TypeScript              Type safety
                  Tailwind CSS            Styling
                  Axios                   HTTP requests

Backend           Python 3.10+            Business logic
                  FastAPI                 API framework
                  Uvicorn                 ASGI server
                  SQLAlchemy              ORM

AI/ML             LangChain               LLM framework
                  LangGraph               Agent orchestration
                  Claude API              Language model

Database          SQLite                  Data persistence
                  SQLAlchemy              Query builder

File Storage      Local filesystem        Photo/document storage
                  Python pathlib          File handling

DevOps            Python venv             Dependency isolation
                  pip                     Package management
                  Git                     Version control
```

## Deployment Architecture (Future)

```
┌──────────────────────────────────────────────────────────┐
│                    PRODUCTION                             │
├──────────────────────────────────────────────────────────┤
│                                                          │
│  Frontend: Vercel                                        │
│  ├─ React app hosted globally                           │
│  ├─ CDN for static assets                               │
│  └─ Automatic deployments from GitHub                   │
│                                                          │
│  Backend: Railway/Render                                │
│  ├─ FastAPI running on container                        │
│  ├─ PostgreSQL database (upgrade from SQLite)           │
│  ├─ Environment variables for secrets                   │
│  └─ Automatic deployments from GitHub                   │
│                                                          │
│  File Storage: AWS S3 or Supabase Storage               │
│  ├─ Customer photos                                     │
│  └─ Documents                                           │
│                                                          │
└──────────────────────────────────────────────────────────┘
```

## Development Environment Setup

```
Local Development:
├─ Frontend: npm run dev (Vite dev server on :5173)
├─ Backend: uvicorn app.main:app --reload (on :8000)
├─ Database: SQLite at ./data/bankpilot.db
└─ File Storage: ./uploads folder

Development Workflow:
├─ Start Backend: uvicorn app.main:app --reload
├─ Start Frontend: npm run dev
├─ Access Frontend: http://localhost:5173
├─ Access Backend: http://localhost:8000
├─ View API Docs: http://localhost:8000/docs
└─ View API Docs: http://localhost:8000/redoc
```

---

This high-level architecture will be refined by the planning agents to include:
- Detailed UML class diagrams
- Complete ER diagrams
- LangGraph workflow state machine
- Folder structure specifications
