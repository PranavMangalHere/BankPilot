# BankPilot Project - End-to-End Implementation Plan

## Context

This is a greenfield kata project to build **BankPilot**, an AI-driven banking platform that helps retail customers with loan applications, eligibility assessment, and relationship manager consultations. The workspace is clean with only requirements documentation (kata.txt) and a presentation deck. We need to build a minimum viable product (MVP) focused on 1-2 core features with GenAI integration across the entire SDLC.

**Key Constraint:** Focus on a working MVP, not comprehensive feature coverage. The challenge emphasizes Gen AI integration throughout Discovery, Design, Implementation, and Testing phases.

**Tech Stack (Confirmed):**
- **Frontend**: React + Vite + TypeScript + Tailwind CSS
- **Backend**: Python 3.10+ with FastAPI + Uvicorn
- **Database**: SQLite + SQLAlchemy ORM
- **AI/Agents**: LangChain + LangGraph + Claude API
- **File Storage**: Local filesystem
- **Deployment**: Vercel (frontend), Railway/Render (backend)

---

## Recommended Approach: Next.js Full-Stack MVP

**Tech Stack:**
- **Frontend:** React with Next.js (TypeScript)
- **Backend:** Next.js API routes
- **Database:** PostgreSQL (simple setup with Docker or cloud)
- **AI/ML:** Claude API (Anthropic) for document analysis and loan recommendations
- **Storage:** File uploads for customer photos/documents
- **Deployment:** Vercel (native Next.js deployment)

**Why This Stack:**
- Unified frontend/backend reduces context switching
- Next.js enables rapid API + UI development
- Claude API excellent for document understanding and reasoning
- Fast prototyping suitable for kata timeline
- Real-time updates easy to implement

---

## MVP Feature Selection (Recommended)

### Primary Features (Core 1-2):
1. **Customer Profile Creation** - Create profile with photo + name + basic details
2. **AI-Assisted Loan Application** - Input customer needs/details → AI suggests suitable loan products

### Secondary (If Time Allows):
- Officer booking (simpler location-based feature)
- Basic status tracking

**Rationale:** Profile + Loan Application form the core loop. Officer booking adds UI complexity; status tracking needs backend integration complexity that can wait for V2.

---

## High-Level Architecture

```
┌─────────────────────────────────────────────────┐
│          Next.js Application (Full-Stack)       │
├─────────────────────────────────────────────────┤
│                                                 │
│  Frontend (React)                 Backend       │
│  ├─ Home / Landing Page          ├─ API Routes │
│  ├─ Profile Creation             ├─ Database   │
│  │  (Photo + Name + Details)      │  Models    │
│  ├─ Loan Application Form        ├─ Claude    │
│  │  (AI Suggestions)             │  Integration│
│  ├─ Results Display              ├─ File      │
│  │  (Recommended Products)        │  Upload    │
│  └─ Dashboard                    └─ Auth      │
│                                                 │
│  Styling: Tailwind CSS                         │
│  State: Next.js App Router + Server Components │
│                                                 │
└─────────────────────────────────────────────────┘
         │
         ├─── Claude API (Document Analysis + Reasoning)
         └─── PostgreSQL (User Profiles + Application History)
```

---

## Implementation Phases

### Phase 1: Project Setup (Day 1)
**Tasks:**
- Initialize Next.js project with TypeScript
- Setup Tailwind CSS for styling
- Create Git repository and initial commit
- Setup environment variables (.env.local)
- Create basic folder structure:
  - `app/` - Next.js App Router pages
  - `app/api/` - API routes
  - `components/` - React components
  - `lib/` - Utility functions and AI integration
  - `public/` - Static assets
  - `types/` - TypeScript types
  - `styles/` - Global styles

**Deliverables:**
- Running Next.js dev server
- Basic home page placeholder
- Git initialized with initial commit

---

### Phase 2: Database & Authentication Setup (Day 1-2)
**Tasks:**
- Setup PostgreSQL (local or cloud)
- Create Prisma ORM schema:
  - `User` table (id, name, email, createdAt)
  - `Profile` table (userId, photoUrl, fullName, details, createdAt)
  - `LoanApplication` table (userId, details, photoUrl, suggestions, status)
- Implement basic authentication (NextAuth.js or JWT)
- Create database connection utilities

**Files to Create:**
- `prisma/schema.prisma` - Database schema
- `lib/db.ts` - Database connection
- `lib/auth.ts` - Authentication helpers
- `app/api/auth/[...nextauth].ts` - Auth API (if using NextAuth)

---

### Phase 3: Profile Creation Feature (Day 2)
**Tasks:**
- Create Profile Creation page UI:
  - Text input: Full Name
  - File upload: Photo (jpg/png)
  - Text area: Short details (financial needs, occupation, etc.)
  - Submit button with validation
- Implement file upload endpoint:
  - Save photo to public/uploads or cloud storage
  - Validate file type and size
  - Return file path
- Create database endpoint to save profile
- Add form validation and error handling

**Files to Create:**
- `app/profile/page.tsx` - Profile creation UI
- `app/api/profile/create.ts` - Profile creation endpoint
- `app/api/upload.ts` - File upload endpoint
- `components/ProfileForm.tsx` - Reusable form component
- `lib/validation.ts` - Input validation helpers

**Testing:**
- Create a profile manually
- Verify photo uploads correctly
- Check database entry created

---

### Phase 4: Claude AI Integration (Day 2-3)
**Tasks:**
- Setup Claude API client with Anthropic SDK
- Create loan suggestion logic:
  - Accept customer details (name, occupation, financial need, photo context)
  - Build prompt for Claude to analyze and suggest loan products
  - Parse Claude response (structured JSON for products)
- Create loan products database (seed data):
  - Personal Loan, Home Loan, Auto Loan, Business Loan, etc.
  - Each with eligibility criteria, interest rates, documents required
- Implement prompt engineering for consistent AI outputs

**Files to Create:**
- `lib/claude.ts` - Claude API client and helpers
- `app/api/loans/suggest.ts` - Loan suggestion endpoint
- `lib/prompts.ts` - Prompt templates
- `lib/loanProducts.ts` - Loan product database
- `types/loan.ts` - TypeScript types for loans

**Prompt Structure Example:**
```
Given customer details:
- Name: {name}
- Occupation: {occupation}
- Financial Need: {need}
- Income Level: {income}

Analyze their situation and suggest 2-3 most suitable loan products from:
[List of available products]

For each suggestion provide:
- Product name
- Eligibility match (0-100%)
- Estimated interest rate range
- Required documents
- Processing time
- Reason for recommendation
```

---

### Phase 5: Loan Application Feature (Day 3)
**Tasks:**
- Create Loan Application page:
  - Form with fields: Financial need, Income level, Occupation, Duration needed
  - Connect to Claude AI for real-time suggestions
  - Display suggested products with details
  - Allow user to submit application
- Implement application submission endpoint
- Create results/confirmation page
- Add loading states and error handling

**Files to Create:**
- `app/loans/page.tsx` - Loan application UI
- `components/LoanForm.tsx` - Loan form component
- `components/LoanSuggestions.tsx` - Display suggestions
- `app/api/loans/apply.ts` - Application submission endpoint
- `app/loans/confirmation.tsx` - Confirmation page

---

### Phase 6: Dashboard & Navigation (Day 4)
**Tasks:**
- Create dashboard showing:
  - User's profile summary
  - Previous applications
  - Recommended products
- Add navigation between pages (Profile → Application → Dashboard)
- Implement links/routing
- Add consistent header/footer
- Create basic styling with Tailwind

**Files to Create:**
- `app/dashboard/page.tsx` - Dashboard page
- `components/Navigation.tsx` - Nav component
- `components/Header.tsx` - Header component
- `components/ApplicationCard.tsx` - Application history card

---

### Phase 7: Testing & Refinement (Day 4-5)
**Tasks:**
- Manual testing:
  - Create multiple profiles
  - Test various loan applications
  - Verify AI suggestions are reasonable
  - Test file uploads and validation
- Bug fixes and UI improvements
- Performance optimization
- Error handling edge cases
- Add logging for debugging

---

### Phase 8: Documentation & Deployment (Day 5)
**Tasks:**
- Create README with:
  - Project overview
  - Setup instructions
  - Environment variable setup
  - Running locally
  - API documentation
- Create user guide with screenshots
- Deploy to Vercel
- Setup CI/CD pipeline basics (GitHub Actions)
- Document AI prompts and decision-making logic

**Files to Create:**
- `README.md` - Project documentation
- `DEPLOYMENT.md` - Deployment guide
- `.github/workflows/deploy.yml` - GitHub Actions workflow
- `docs/API.md` - API documentation
- `docs/AI_PROMPTS.md` - AI prompt documentation

---

## Critical Files & Patterns

### Core Database Models:
- `prisma/schema.prisma` - Defines User, Profile, LoanApplication

### AI Integration Pattern:
```typescript
// lib/claude.ts
async function suggestLoans(customerDetails: CustomerInput) {
  const prompt = buildPrompt(customerDetails);
  const response = await claude.messages.create({
    model: "claude-opus-5-5",
    messages: [{ role: "user", content: prompt }],
  });
  return parseLoans(response.content[0].text);
}
```

### API Route Pattern:
```typescript
// app/api/loans/suggest.ts
export async function POST(request: Request) {
  const data = await request.json();
  const suggestions = await suggestLoans(data);
  return Response.json(suggestions);
}
```

---

## Verification & Testing

### End-to-End Flow:
1. **Create Profile:** Home → Click "Create Profile" → Fill name, upload photo, add details → Confirm saved
2. **Apply for Loan:** Dashboard → Click "Apply for Loan" → Fill form → AI generates suggestions → View results
3. **History:** Dashboard shows past applications and profiles
4. **UI/UX:** Responsive on mobile and desktop, smooth transitions

### Database Verification:
```bash
# Check profiles created
SELECT * FROM "Profile" LIMIT 10;

# Check applications submitted
SELECT * FROM "LoanApplication" LIMIT 10;
```

### AI Output Validation:
- Claude responses are valid JSON
- All 2-3 recommended products exist in database
- Eligibility percentages are 0-100
- Required documents are relevant to product type

---

## Success Criteria (MVP Definition)

✅ User can create a profile with photo and name  
✅ System accepts loan application inputs  
✅ Claude AI generates meaningful loan suggestions  
✅ Suggestions are displayed clearly to user  
✅ All data persists in database  
✅ No critical bugs in core flow  
✅ Deployment works (Vercel or similar)  

---

## Alternative Considerations

If time is very limited, further simplify:
- Skip authentication initially (single user mode)
- Use in-memory storage instead of database (for testing)
- Use mock Claude responses instead of real API calls
- Deploy on free tier hosting (Vercel, Railway, etc.)

---

## Architecture Documents Generated

**Complete architecture design with UML diagrams and detailed specifications:**

1. **system-architecture.md** - High-level system flows & data models
2. **database-schema.md** - 13 database tables with relationships & sample queries
3. **backend-architecture.md** - FastAPI routes, services, LangGraph workflows
4. **frontend-architecture.md** - React components, routing, state management, TypeScript types

**What's Documented:**

✅ 13 Database Tables with relationships  
✅ 7 FastAPI Route Modules (auth, profiles, loans, documents, officers, consultations, notifications)  
✅ 8 Service Classes with business logic  
✅ LangGraph Agent with 8 nodes + conditional routing  
✅ React component hierarchy with 50+ components  
✅ React Router structure with 10 key routes  
✅ Context API state management strategy  
✅ Complete TypeScript type definitions  
✅ Request/Response schemas  
✅ File structure with 100+ files  
✅ Implementation sequencing & dependencies  
✅ Design decisions & rationale  
✅ Error handling & recovery paths  

---

## Next Steps (Ready for Implementation)

1. ✅ **Tech Stack Decided** - React + Vite + FastAPI + SQLite + LangGraph
2. ✅ **Architecture Designed** - Full system design with UML & state machines
3. ✅ **Data Models Specified** - 13 tables with relationships
4. ✅ **API Endpoints Defined** - 25+ endpoints across 7 route modules
5. ✅ **AI Workflow Designed** - LangGraph with 8 specialized nodes
6. ✅ **Frontend Components Planned** - 50+ components with TypeScript
7. ✅ **State Management Strategy** - Context API + local state patterns

**Ready to Begin Phase 1: Project Setup**
- Initialize frontend repo (React + Vite)
- Initialize backend repo (FastAPI + LangChain)
- Set up Git & version control
- Create environment configurations
- Begin database schema migrations
