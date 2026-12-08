# BankPilot Frontend Architecture - React + Vite + TypeScript + Tailwind

**See the detailed output from the frontend architecture planning agent above for complete component hierarchy, routing, state management, TypeScript types, and design decisions.**

## Quick Reference

### Tech Stack
- **Framework**: React + Vite + TypeScript
- **Styling**: Tailwind CSS
- **HTTP Client**: Axios
- **State Management**: Context API (React.useContext)
- **Routing**: React Router v6+
- **UI Components**: Custom components + shadcn/ui (optional)

### Folder Structure Summary
```
frontend/src/
├── components/
│   ├── common/      (Header, Footer, Layout)
│   ├── ui/          (Button, Input, Card, Modal)
│   ├── forms/       (ProfileForm, LoanApplicationForm)
│   ├── display/     (LoanCard, ApplicationCard, Cards)
│   └── features/    (ProfileCreation, LoanApplication, etc.)
├── pages/           (Home, Dashboard, Settings, etc.)
├── hooks/           (useAuth, useProfile, useLoanApplication)
├── services/        (api.ts, authService, loanService)
├── context/         (AuthContext, LoanContext, UIContext)
├── types/           (Full TypeScript interfaces)
├── utils/           (validators, formatters, helpers)
└── config/          (API, routes, feature flags)
```

### Key Design Decisions
1. **Context API over Redux**: Simpler for MVP, easier onboarding
2. **Vite over CRA**: 10x faster startup, ES modules, better dev experience
3. **Local State First**: Only promote to context if needed by 2+ component trees
4. **Service Layer**: Centralized API calls, easier to mock in tests
5. **TypeScript Strict Mode**: Type safety, compile-time bug detection
6. **Multi-Step Forms**: Reusable abstraction via custom hook
7. **Lazy Loading Routes**: Code splitting for performance
8. **Error Boundary**: Graceful error handling for the entire app

### React Routes
```
/                    → Home Page
/auth/login          → Login Page
/auth/signup         → Signup Page
/profile/create      → Profile Creation (Multi-step)
/loans/apply         → Loan Application Form
/loans/suggestions   → AI Loan Suggestions
/dashboard           → Application Dashboard
/applications        → Application History
/officer-booking     → Officer Consultation Booking
/settings            → User Settings
```

### State Management Strategy
- **Global (Context)**: User auth, current profile, active loan app, UI theme
- **Local (useState)**: Form inputs, temp selections, loading states

### TypeScript Type Coverage
- Complete interfaces for: User, Profile, LoanApplication, LoanProduct
- API request/response schemas with strict typing
- Custom types for ENUMS (ApplicationStatus, LoanType, etc.)
- 100% TypeScript coverage for components

### Critical Files for Implementation
- `src/App.tsx` - Router + Context Providers
- `src/context/LoanContext.tsx` - Global loan state
- `src/services/api.ts` - Base API client
- `src/pages/LoanApplication.tsx` - Multi-step form
- `src/types/index.ts` - Centralized types
- `vite.config.ts` - Build configuration
- `tailwind.config.js` - Design system
