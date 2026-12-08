# Phase 5: Frontend Core Setup

**Duration:** 3-4 hours

## Tasks
- Setup React Router
- Create page components
- Configure API client
- Add Context providers

## Key Files
- `src/pages/Home.tsx`
- `src/pages/ProfileCreate.tsx`  
- `src/pages/LoanApplication.tsx`
- `src/pages/Dashboard.tsx`
- `src/services/api.ts`
- `src/context/AuthContext.tsx`

## Routes
```tsx
<BrowserRouter>
  <Routes>
    <Route path="/" element={<Home />} />
    <Route path="/profile/create" element={<ProfileCreate />} />
    <Route path="/loans/apply" element={<LoanApplication />} />
    <Route path="/dashboard" element={<Dashboard />} />
  </Routes>
</BrowserRouter>
```
