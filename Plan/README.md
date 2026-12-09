# BankPilot Implementation Plan

**Project:** AI-Driven Banking Platform for Loan Applications  
**Tech Stack:** React + Vite + FastAPI + SQLite + LangGraph + Claude API

---

## 📋 Implementation Phases

| Phase | Title | Duration | Status | Focus Area |
|-------|-------|----------|--------|------------|
| **1** | [Project Setup](./Phase-1-Project-Setup.md) | 2-3 hrs | 🔵 Ready | Frontend + Backend initialization |
| **2** | [Database Setup](./Phase-2-Database-Setup.md) | 2-3 hrs | ⏳ Pending | SQLAlchemy models + seed data |
| **3** | [Backend Core APIs](./Phase-3-Backend-Core.md) | 3-4 hrs | ⏳ Pending | Auth + Profile + File upload |
| **4** | [AI Integration](./Phase-4-AI-Integration.md) | 4-5 hrs | ⏳ Pending | LangGraph + Claude API |
| **5** | [Frontend Core](./Phase-5-Frontend-Core.md) | 3-4 hrs | ⏳ Pending | Pages + Components + Routing |
| **6** | [Profile Feature](./Phase-6-Profile-Feature.md) | 2-3 hrs | ⏳ Pending | Profile creation end-to-end |
| **7** | [Loan Application](./Phase-7-Loan-Application.md) | 4-5 hrs | ⏳ Pending | Loan app + AI recommendations |
| **8** | [Testing & Deployment](./Phase-8-Testing-Deployment.md) | 2-3 hrs | ⏳ Pending | QA + Deploy |

**Total Estimated Time:** 22-30 hours

---

## 🎯 MVP Features

### Core Features (Must Have)
✅ **Profile Creation** - User can create profile with photo  
✅ **AI Loan Recommendations** - LangGraph analyzes and suggests products  
✅ **Application Submission** - User can apply for suggested loans

### Optional Features (Nice to Have)
⏳ **Officer Booking** - Book consultation with loan officers  
⏳ **Status Tracking** - Real-time application status updates  
⏳ **Dashboard** - View application history

---

## 🔄 Workflow

```
Phase 1 → Phase 2 → Phase 3 → Phase 4
                                  ↓
Phase 8 ← Phase 7 ← Phase 6 ← Phase 5
```

**Dependencies:**
- Phases 1-4: Backend stack (sequential)
- Phase 5: Frontend setup (after Phase 4)
- Phases 6-7: Feature implementation (after Phase 5)
- Phase 8: Testing & deployment (after Phase 7)

---

## 📊 Progress Tracking

### Phase Completion Checklist

- [ ] **Phase 1:** Both servers running (frontend + backend)
- [ ] **Phase 2:** Database created with 3 loan products
- [ ] **Phase 3:** Auth + Profile APIs working
- [ ] **Phase 4:** LangGraph agent returns loan suggestions
- [ ] **Phase 5:** Frontend pages + routing setup
- [ ] **Phase 6:** Profile creation works end-to-end
- [ ] **Phase 7:** Loan application + AI suggestions working
- [ ] **Phase 8:** Deployed and accessible via URL

---

## 🚀 Quick Start

```bash
# Start Backend
cd backend
source venv/Scripts/activate
uvicorn app.main:app --reload

# Start Frontend (new terminal)
cd frontend
npm run dev
```

**URLs:**
- Frontend: http://localhost:5173
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

---

## 📁 Project Structure

```
GEN-AI kata/
├── frontend/           (React + Vite + TypeScript)
├── backend/            (FastAPI + LangGraph + SQLite)
├── Plan/               (Phase-by-phase guides)
├── docs/               (Architecture documentation)
└── uploads/            (User photos & documents)
```

---

## 🎓 Learning Resources

### FastAPI
- Docs: https://fastapi.tiangolo.com/
- Tutorial: https://fastapi.tiangolo.com/tutorial/

### LangGraph
- Docs: https://langchain-ai.github.io/langgraph/
- Examples: https://github.com/langchain-ai/langgraph/tree/main/examples

### React + Vite
- Vite: https://vitejs.dev/
- React Router: https://reactrouter.com/

### SQLAlchemy
- Docs: https://docs.sqlalchemy.org/

---

## 💡 Tips

1. **Complete phases sequentially** - Each phase builds on the previous
2. **Test after each phase** - Verify before moving forward
3. **Git commit after each phase** - Track progress
4. **Ask for help** - If stuck, review architecture docs
5. **MVP mindset** - Focus on core features first

---

## 🐛 Common Issues

| Issue | Solution |
|-------|----------|
| Port 8000 in use | `uvicorn app.main:app --reload --port 8001` |
| Database locked | Close all DB browsers, restart server |
| CORS error | Check CORS middleware in `app/main.py` |
| Module not found | Activate venv: `source venv/Scripts/activate` |
| npm install fails | Delete `node_modules`, run `npm install` again |

---

## 📞 Support

- Architecture docs: `/docs` folder
- Phase guides: This `/Plan` folder
- Tech stack help: Check official documentation links above

---

**Last Updated:** 2026-12-07  
**Version:** 1.0.0


# AI recomendation working 

Here is the compiled LangGraph for the recommendation agent. I got it by building the real graph with build_loan_graph() and reading its nodes and edges, so this matches the code.

            ┌───────────┐
            │  __start__│
            └─────┬─────┘
                  ▼
            ┌───────────┐
            │  extract  │   reads income + credit score from profile
            └─────┬─────┘
                  ▼
            ┌───────────┐
            │  filter   │   drops products failing amount / income / credit rules
            └─────┬─────┘
                  ▼
            ┌───────────┐
            │   score   │   0–100 eligibility score, sorted high → low
            └─────┬─────┘
                  ▼
            ┌───────────┐
            │ recommend │   LLM picks best 3 (falls back to rules on failure)
            └─────┬─────┘
                  ▼
            ┌───────────┐
            │  __end__  │
            └───────────┘

Mermaid version (paste into any Mermaid viewer, such as GitHub markdown):

mermaid
graph TD;
    __start__([start]) --> extract;
    extract --> filter;
    filter --> score;
    score --> recommend;
    recommend --> __end__([end]);

What the graph shows

- It's a straight line. There are no branches or conditional edges. Every request runs all four nodes in order.
- Only recommend calls the LLM. The other three nodes are plain Python.
- Each node returns only the fields it changes. LangGraph merges them into a shared state. reasoning_trace is the one field that accumulates across nodes.
- Graph code: backend/app/agents/loan_graph.py (wiring) and backend/app/agents/loan_agent.py (the node functions).