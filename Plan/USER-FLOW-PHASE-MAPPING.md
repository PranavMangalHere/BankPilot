# BankPilot User Flow → Implementation Phase Mapping

**Complete journey from landing to loan approval with phase mapping**

---

## 🎯 Complete User Journey (Mapped to Phases)

### **User Persona: Aisha (29, Marketing Manager)**
- Wants: ₹4,50,000 for bike + kitchen renovation
- Status: First-time loan applicant
- Preference: Digital-first, but wants human consultation

---

## 📱 Phase 1: Landing & Account Setup

### User Actions → Phase Implementation

```
┌─────────────────────────────────────────────────────────────────┐
│ STEP 1: LANDING PAGE (Homepage)                                 │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│ User Visit: http://localhost:5173                              │
│ ├─ Sees: Hero section, "Get Started" button                    │
│ ├─ Reads: Features overview                                    │
│ └─ Clicks: "Sign Up"                                           │
│                                                                 │
│ 🔧 IMPLEMENTATION:                                              │
│ ├─ Phase 1: Frontend setup (Vite + React)                      │
│ ├─ Phase 5: Home.tsx page component                            │
│ └─ File: frontend/src/pages/Home.tsx                           │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│ STEP 2: SIGNUP FORM                                             │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│ User fills:                                                     │
│ ├─ Email: "aisha@example.com"                                  │
│ ├─ Phone: "+91-9876543210"                                     │
│ └─ Password: "********"                                        │
│                                                                 │
│ Clicks "Sign Up" →                                             │
│                                                                 │
│ 🔧 IMPLEMENTATION:                                              │
│ ├─ Phase 3: Auth system (JWT)                                  │
│ ├─ Phase 5: Signup.tsx component                               │
│ │                                                               │
│ ├─ Frontend: POST /api/auth/signup                             │
│ │   File: frontend/src/services/authService.ts                 │
│ │                                                               │
│ └─ Backend: Auth route                                         │
│     File: backend/app/routes/auth.py                            │
│     Function: signup()                                          │
│     - Hash password                                             │
│     - Create User in database (Phase 2)                         │
│     - Send verification email                                   │
│                                                                 │
│ Database: users table (Phase 2)                                 │
│ ├─ user_id: 1                                                  │
│ ├─ email: "aisha@example.com"                                  │
│ ├─ password_hash: "$2b$12$..."                                 │
│ └─ is_verified: False                                          │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│ STEP 3: EMAIL VERIFICATION                                      │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│ User receives: Verification code via email                      │
│ Enters: 6-digit code                                           │
│ Clicks: "Verify"                                               │
│                                                                 │
│ 🔧 IMPLEMENTATION:                                              │
│ ├─ Phase 3: Verification endpoint                              │
│ ├─ Backend: POST /api/auth/verify                              │
│ └─ Updates: is_verified = True                                 │
│                                                                 │
│ Redirects to: /profile/create ✅                               │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

**Time:** 2-3 minutes  
**Phases Used:** 1, 2, 3, 5

---

## 👤 Phase 2: Profile Creation (Core Feature)

### User Actions → Phase Implementation

```
┌─────────────────────────────────────────────────────────────────┐
│ STEP 4: PERSONAL DETAILS FORM                                   │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│ Page: /profile/create                                          │
│                                                                 │
│ User fills multi-step form:                                     │
│                                                                 │
│ [Step 1/4] Personal Info                                       │
│ ├─ Full Name: "Aisha Khan"                                     │
│ ├─ Date of Birth: "1997-03-15" (Age: 29)                       │
│ ├─ Gender: "Female"                                            │
│ └─ Marital Status: "Single"                                    │
│                                                                 │
│ 🔧 IMPLEMENTATION:                                              │
│ ├─ Phase 6: Profile creation feature                           │
│ ├─ Component: frontend/src/components/forms/ProfileForm.tsx    │
│ ├─ Validation: Yup schema / React Hook Form                    │
│ └─ State: Local state (useState)                               │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│ STEP 5: PHOTO UPLOAD                                            │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│ [Step 2/4] Upload Photo                                        │
│ ├─ Click "Choose File" or "Take Photo"                         │
│ ├─ Select: aisha_photo.jpg (2.3 MB)                            │
│ └─ Preview shows uploaded image                                │
│                                                                 │
│ 🔧 IMPLEMENTATION:                                              │
│ ├─ Phase 6: Photo upload component                             │
│ ├─ Component: PhotoUpload.tsx                                  │
│ │                                                               │
│ ├─ Frontend: Uploads to backend                                │
│ │   POST /api/upload/photo                                     │
│ │   File: frontend/src/services/uploadService.ts               │
│ │                                                               │
│ └─ Backend: File storage                                       │
│     Phase 3: Upload route                                       │
│     File: backend/app/routes/upload.py                          │
│     Saves to: backend/uploads/photos/aisha_1.jpg                │
│     Returns: {"path": "/uploads/photos/aisha_1.jpg"}            │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│ STEP 6: EMPLOYMENT DETAILS                                      │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│ [Step 3/4] Employment                                          │
│ ├─ Occupation: "Marketing Manager"                             │
│ ├─ Employment Type: "Salaried"                                 │
│ ├─ Employer: "ABC Corp"                                        │
│ ├─ Experience: "3 years"                                       │
│ ├─ Monthly Income: "₹60,000"                                   │
│ └─ Annual Income: "₹7,20,000" (auto-calculated)                │
│                                                                 │
│ 🔧 IMPLEMENTATION:                                              │
│ ├─ Phase 6: Form validation                                    │
│ ├─ Auto-calculation: monthly * 12                              │
│ └─ State: formData object                                      │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│ STEP 7: REVIEW & SUBMIT                                         │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│ [Step 4/4] Review Profile                                      │
│ ├─ Shows all entered data                                      │
│ ├─ Photo preview                                               │
│ └─ User clicks "Create Profile"                                │
│                                                                 │
│ 🔧 IMPLEMENTATION:                                              │
│ ├─ Phase 6: Profile submission                                 │
│ │                                                               │
│ ├─ Frontend: Sends data to API                                 │
│ │   POST /api/profiles/create                                  │
│ │   Payload: {                                                 │
│ │     user_id: 1,                                              │
│ │     first_name: "Aisha",                                     │
│ │     last_name: "Khan",                                       │
│ │     occupation: "Marketing Manager",                         │
│ │     annual_income: 720000,                                   │
│ │     photo_url: "/uploads/photos/aisha_1.jpg"                 │
│ │   }                                                          │
│ │                                                               │
│ └─ Backend: Profile route (Phase 3)                            │
│     File: backend/app/routes/profiles.py                        │
│     Function: create_profile()                                  │
│     - Validates data                                            │
│     - Creates Profile record (Phase 2 model)                    │
│     - Links to User                                             │
│     - Returns: profile_id                                       │
│                                                                 │
│ Database: profiles table (Phase 2)                              │
│ ├─ profile_id: 1                                               │
│ ├─ user_id: 1 (FK)                                             │
│ ├─ first_name: "Aisha"                                         │
│ ├─ annual_income: 720000                                       │
│ ├─ photo_url: "/uploads/photos/aisha_1.jpg"                    │
│ └─ profile_status: "ACTIVE" ✅                                 │
│                                                                 │
│ Redirects to: /dashboard                                       │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

**Time:** 5-7 minutes  
**Phases Used:** 2, 3, 5, 6

---

## 💰 Phase 3: Loan Application (AI Core Feature)

### User Actions → Phase Implementation

```
┌─────────────────────────────────────────────────────────────────┐
│ STEP 8: DASHBOARD LANDING                                       │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│ Page: /dashboard                                               │
│                                                                 │
│ Shows:                                                          │
│ ├─ Welcome message: "Welcome, Aisha!"                          │
│ ├─ Profile card (photo, name, income)                          │
│ ├─ Big CTA: "Apply for a Loan" button                          │
│ └─ Empty state: "No applications yet"                          │
│                                                                 │
│ User clicks: "Apply for a Loan" →                             │
│                                                                 │
│ 🔧 IMPLEMENTATION:                                              │
│ ├─ Phase 5: Dashboard.tsx page                                 │
│ ├─ Phase 7: Dashboard API integration                          │
│ │                                                               │
│ ├─ Frontend: Fetches user data                                 │
│ │   GET /api/profiles/{profile_id}                             │
│ │   GET /api/loans/applications?user_id=1                      │
│ │                                                               │
│ └─ Backend: Profile + Loan routes (Phase 3)                    │
│                                                                 │
│ Navigates to: /loans/apply                                     │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│ STEP 9: DESCRIBE LOAN NEED                                      │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│ Page: /loans/apply                                             │
│                                                                 │
│ Form:                                                           │
│ ┌──────────────────────────────────────────┐                   │
│ │ What do you need the loan for?           │                   │
│ │                                          │                   │
│ │ [Text Area - 500 chars max]              │                   │
│ │ "I need funds for buying a bike and      │                   │
│ │  renovating my kitchen. The bike costs   │                   │
│ │  ₹1.5L and kitchen work is ₹3L."         │                   │
│ │                                          │                   │
│ │ Desired Amount: ₹4,50,000                │                   │
│ │ Duration: 36 months                      │                   │
│ │                                          │                   │
│ │ [Get AI Recommendations] 🤖              │                   │
│ └──────────────────────────────────────────┘                   │
│                                                                 │
│ User clicks: "Get AI Recommendations" →                        │
│                                                                 │
│ 🔧 IMPLEMENTATION:                                              │
│ ├─ Phase 7: Loan application form                              │
│ ├─ Component: LoanApplicationForm.tsx                          │
│ ├─ Validation: Check amount > 50,000                           │
│ └─ State: loanFormData                                         │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│ STEP 10: AI PROCESSING (LangGraph Workflow) ⏳                  │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│ Loading Screen: "AI analyzing your request..." (10-15 sec)     │
│                                                                 │
│ 🔧 IMPLEMENTATION:                                              │
│ ├─ Phase 4: LangGraph agent                                    │
│ ├─ Phase 7: Frontend triggers workflow                         │
│ │                                                               │
│ ├─ Frontend: Calls recommendation API                          │
│ │   POST /api/loans/recommend                                  │
│ │   Payload: {                                                 │
│ │     user_id: 1,                                              │
│ │     loan_need: "bike + kitchen renovation",                  │
│ │     loan_amount: 450000,                                     │
│ │     duration: 36                                             │
│ │   }                                                          │
│ │                                                               │
│ └─ Backend: LangGraph Workflow (Phase 4)                       │
│     File: backend/app/agents/loan_agent.py                      │
│                                                                 │
│     ┌─────────────────────────────────────┐                    │
│     │ LangGraph Workflow Execution:       │                    │
│     ├─────────────────────────────────────┤                    │
│     │                                     │                    │
│     │ Node 1: Extract Customer Data       │                    │
│     │ ├─ Fetch profile (profile_id=1)    │                    │
│     │ ├─ Income: ₹7,20,000                │                    │
│     │ └─ CIBIL: 735 (from profile)        │                    │
│     │                                     │                    │
│     │ Node 2: Analyze Documents (Skip)    │                    │
│     │ └─ No docs uploaded yet             │                    │
│     │                                     │                    │
│     │ Node 3: Analyze Photo (Optional)    │                    │
│     │ └─ Age: ~29 years                   │                    │
│     │                                     │                    │
│     │ Node 4: Verify Income               │                    │
│     │ └─ Verified: ₹7,20,000 annual       │                    │
│     │                                     │                    │
│     │ Node 5: Fetch Credit Score          │                    │
│     │ └─ CIBIL: 735 (Good) ✅             │                    │
│     │                                     │                    │
│     │ Node 6: Filter Products             │                    │
│     │ ├─ Query: loan_products table       │                    │
│     │ ├─ Filter: amount ≤ ₹10L            │                    │
│     │ ├─ Filter: CIBIL ≥ 650              │                    │
│     │ └─ Found: 3 products                │                    │
│     │   • Personal Loan                   │                    │
│     │   • Auto Loan                       │                    │
│     │   • Home Improvement Loan           │                    │
│     │                                     │                    │
│     │ Node 7: Score Eligibility           │                    │
│     │ ├─ Personal Loan: 92/100            │                    │
│     │ │   - Income fit: 25/25             │                    │
│     │ │   - CIBIL fit: 24/25              │                    │
│     │ │   - Purpose match: 23/25          │                    │
│     │ │   - Employment: 20/25             │                    │
│     │ │                                   │                    │
│     │ ├─ Auto Loan: 88/100                │                    │
│     │ └─ Home Improvement: 85/100         │                    │
│     │                                     │                    │
│     │ Node 8: Generate Reasoning (Claude) │                    │
│     │ ├─ Calls: Claude API (Phase 4)      │                    │
│     │ ├─ Prompt: Customer profile +       │                    │
│     │ │          Eligible products         │                    │
│     │ └─ Returns: Reasoning for each      │                    │
│     │                                     │                    │
│     └─────────────────────────────────────┘                    │
│                                                                 │
│     Returns to Frontend:                                        │
│     {                                                           │
│       "recommendations": [                                      │
│         {                                                       │
│           "rank": 1,                                            │
│           "product_name": "Personal Loan",                      │
│           "eligibility_score": 92,                              │
│           "reasoning": "Best match for your needs...",          │
│           "monthly_emi": 14320,                                 │
│           "interest_rate": 9.5                                  │
│         },                                                      │
│         {...}, {...}                                            │
│       ],                                                        │
│       "processing_time_ms": 12340                               │
│     }                                                           │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│ STEP 11: VIEW RECOMMENDATIONS                                   │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│ Shows 3 AI-recommended loan products:                          │
│                                                                 │
│ 🥇 Rank 1: BankPilot Personal Loan                            │
│ ├─ Amount: ₹4,50,000                                           │
│ ├─ EMI: ₹14,320 × 36 months                                    │
│ ├─ Interest: 9.5% p.a.                                         │
│ ├─ Eligibility: 92% ⭐⭐⭐⭐⭐                                    │
│ ├─ Approval Odds: 85%                                          │
│ │                                                               │
│ ├─ ✅ Why This Works:                                          │
│ │   • Income 1.6x minimum requirement                          │
│ │   • Excellent CIBIL (735)                                    │
│ │   • No existing loans                                        │
│ │                                                               │
│ └─ [Select This Loan]                                          │
│                                                                 │
│ 🥈 Rank 2: Auto Loan (88%)                                     │
│ 🥉 Rank 3: Home Improvement (85%)                              │
│                                                                 │
│ User clicks: "Select This Loan" (Personal Loan) →             │
│                                                                 │
│ 🔧 IMPLEMENTATION:                                              │
│ ├─ Phase 7: Recommendation display                             │
│ ├─ Component: LoanSuggestionCard.tsx                           │
│ ├─ Component: RecommendationsList.tsx                          │
│ └─ State: selectedLoan                                         │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│ STEP 12: SUBMIT APPLICATION                                     │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│ Confirmation Screen:                                            │
│ ├─ Shows selected product details                              │
│ ├─ Checkboxes for consent                                      │
│ │   ☑ Credit bureau check                                     │
│ │   ☑ Financial data usage                                    │
│ │   ☑ Terms & Conditions                                      │
│ │                                                               │
│ └─ User clicks: "Submit Application"                           │
│                                                                 │
│ 🔧 IMPLEMENTATION:                                              │
│ ├─ Phase 7: Application submission                             │
│ │                                                               │
│ ├─ Frontend: Creates application                               │
│ │   POST /api/loans/apply                                      │
│ │   Payload: {                                                 │
│ │     profile_id: 1,                                           │
│ │     product_id: 1,                                           │
│ │     loan_amount: 450000,                                     │
│ │     tenure_months: 36,                                       │
│ │     loan_purpose: "bike + kitchen"                           │
│ │   }                                                          │
│ │                                                               │
│ └─ Backend: Loan application route (Phase 3)                   │
│     File: backend/app/routes/loans.py                           │
│     Function: create_application()                              │
│     - Generates application_code: "APP-2026-001234"             │
│     - Creates LoanApplication record (Phase 2)                  │
│     - Saves AI suggestions                                      │
│     - Status: "SUBMITTED"                                       │
│                                                                 │
│ Database: loan_applications table (Phase 2)                     │
│ ├─ application_id: 1                                           │
│ ├─ application_code: "APP-2026-001234"                         │
│ ├─ profile_id: 1                                               │
│ ├─ product_id: 1                                               │
│ ├─ status: "SUBMITTED" ✅                                      │
│ └─ created_at: 2026-12-07 15:30:00                             │
│                                                                 │
│ Redirects to: /loans/confirmation                              │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

**Time:** 8-12 minutes  
**Phases Used:** 2, 3, 4, 5, 7

---

## ✅ Phase Summary: What Implements What

```
┌─────────────────────────────────────────────────────────────────┐
│                 USER JOURNEY → PHASE MAPPING                     │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│ Journey Step                    Phase(s)        Files           │
│ ───────────────────────────────────────────────────────────────│
│                                                                 │
│ 1. Homepage Visit               1, 5           Home.tsx         │
│ 2. Signup Form                  3, 5           auth.py          │
│ 3. Email Verification           3              auth.py          │
│ 4. Personal Details             6              ProfileForm.tsx  │
│ 5. Photo Upload                 3, 6           upload.py        │
│ 6. Employment Info              6              ProfileForm.tsx  │
│ 7. Submit Profile               2, 3, 6        profiles.py      │
│ 8. Dashboard View               5, 7           Dashboard.tsx    │
│ 9. Loan Need Description        7              LoanForm.tsx     │
│ 10. AI Processing (LangGraph)   4              loan_agent.py    │
│ 11. View Recommendations        4, 7           LoanCard.tsx     │
│ 12. Submit Application          2, 3, 7        loans.py         │
│ 13. Confirmation                7              Confirmation.tsx │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## 🔄 Phase Dependency Flow

```
Phase 1: Project Setup
  ↓
  ├─ Installs: Python, Node.js, dependencies
  ├─ Creates: Folder structures
  └─ Verifies: Both servers running
  
Phase 2: Database
  ↓
  ├─ Creates: 5 SQLAlchemy models
  ├─ Seeds: 3 loan products
  └─ Enables: Data persistence
  
Phase 3: Backend Core
  ↓
  ├─ Implements: Auth (signup/login)
  ├─ Implements: Profile CRUD
  ├─ Implements: File upload
  └─ Enables: Steps 2-7 of user journey
  
Phase 4: AI Integration
  ↓
  ├─ Setup: Claude API client
  ├─ Builds: LangGraph workflow
  └─ Enables: Step 10 (AI recommendations)
  
Phase 5: Frontend Core
  ↓
  ├─ Creates: Page components
  ├─ Setup: React Router
  └─ Enables: UI for all steps
  
Phase 6: Profile Feature
  ↓
  ├─ Connects: Frontend ↔ Backend
  ├─ Implements: Steps 4-7
  └─ Enables: Complete profile creation
  
Phase 7: Loan Application
  ↓
  ├─ Connects: Frontend ↔ AI
  ├─ Implements: Steps 9-12
  └─ Enables: Complete loan flow
  
Phase 8: Testing & Deploy
  ↓
  ├─ Tests: End-to-end flows
  ├─ Deploys: Production
  └─ Enables: Public access
```

---

## 📊 Feature → Phase Matrix

| Feature | Backend | Frontend | AI | Database |
|---------|---------|----------|-----|----------|
| **Signup** | Phase 3 | Phase 5 | - | Phase 2 |
| **Profile Creation** | Phase 3 | Phase 6 | - | Phase 2 |
| **Photo Upload** | Phase 3 | Phase 6 | - | - |
| **Loan Recommendations** | Phase 3 | Phase 7 | **Phase 4** | Phase 2 |
| **Application Submit** | Phase 3 | Phase 7 | - | Phase 2 |
| **Dashboard** | Phase 3 | Phase 5 | - | Phase 2 |

---

## 🎯 MVP Completion Milestones

```
✅ Milestone 1: Infrastructure Ready
   Phases: 1, 2
   Test: Servers run + Database has products
   
✅ Milestone 2: Auth Works
   Phases: 1, 2, 3, 5
   Test: User can signup and login
   
✅ Milestone 3: Profile Creation Works
   Phases: 1, 2, 3, 5, 6
   Test: User can create profile with photo
   
✅ Milestone 4: AI Recommendations Work
   Phases: 1, 2, 3, 4, 5, 7
   Test: User gets 3 AI-suggested loans
   
✅ Milestone 5: Full Flow Works
   Phases: 1, 2, 3, 4, 5, 6, 7
   Test: Signup → Profile → Loan → Recommendations
   
✅ Milestone 6: Production Ready
   Phases: All 8
   Test: Deployed and accessible via URL
```

---

## 🚀 Start Implementation

**Next Step:** Begin with Phase 1

```bash
# Open Phase 1 guide
code "c:/Users/PranavMangal/Desktop/GEN-AI kata/Plan/Phase-1-Project-Setup.md"

# Follow step-by-step checklist
# Estimated time: 2-3 hours
```

---

**Happy Coding!** 🎉
