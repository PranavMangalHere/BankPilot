# Phase 8: Testing & Deployment

**Duration:** 2-3 hours

## Testing Checklist
- [ ] Signup → Login flow works
- [ ] Profile creation saves to DB
- [ ] Photo upload works
- [ ] Loan recommendations generated
- [ ] AI reasoning displayed
- [ ] Dashboard shows applications

## Deployment

### Backend (Railway/Render)
```bash
# requirements.txt
# runtime.txt: python-3.10.0
# Procfile: web: uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

### Frontend (Vercel)
```bash
npm run build
# Deploy: vercel --prod
```

## Final Checks
- Environment variables set
- CORS configured for production
- Database backed up
- API documentation complete
