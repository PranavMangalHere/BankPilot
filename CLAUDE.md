# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

BankPilot: AI-driven retail banking app (kata project). Customers create a profile (with photo), get AI loan-product recommendations, apply, and track applications. Stack: React 18 + Vite + Tailwind 4 (frontend), FastAPI + SQLAlchemy + SQLite (backend), LangGraph + LangChain (AI). Design docs live at the repo root (`system-architecture.md`, `backend-architecture.md`, `frontend-architecture.md`, `database-schema.md`) and phased plans in `Plan/` (phases 1-7 are implemented; Phase 8 is testing/deployment). `kata.txt` holds the original problem statement. These docs are plans and may mention Claude API specifics that differ from the code (see LLM below).

## Commands

Backend (run from `backend/`; a `venv/` is checked out locally, Windows: `venv\Scripts\activate`):
- Install: `pip install -r requirements.txt`; copy `.env.example` to `.env`
- Run: `uvicorn app.main:app --reload` (port 8000; CORS only allows `http://localhost:5173`)
- Create tables: `python -m app.init_db`; seed loan products: `python -m app.seed_data`
- Tests: `pytest`; single test: `pytest tests/test_loans_api.py::test_name -x`

Frontend (run from `frontend/`):
- `npm install`, `npm run dev` (port 5173), `npm run build` (runs `tsc -b` first), `npm run lint`
- API base URL from `VITE_API_URL`, default `http://localhost:8000`. No frontend test runner is configured.

## Architecture

**Backend (`backend/app/`)**: routes (`auth`, `products`, `profiles`, `upload`, `loans`, all under `/api/...`) -> schemas (Pydantic) -> models (SQLAlchemy 2.0, `models/__init__.py` registers all on `Base`). `main.py` also serves uploaded photos statically at `/uploads`. Tables are created via `create_all` (`init_db.py`); `alembic/` is configured but has no migrations.

**Config**: `config.py` (pydantic-settings, reads `.env`). `JWT_SECRET_KEY` is required; the app will not import without it. Note `.env.example` lists `CLAUDE_API_KEY`, but the code reads `LLM_PROVIDER`, `LLM_MODEL`, `LLM_API_KEY`, `LLM_BASE_URL`, `LLM_TIMEOUT_SECONDS` (default provider is `openai`/`gpt-4o`).

**AI flow**: `POST /api/loans/recommend` runs a LangGraph pipeline (`agents/loan_graph.py`): `extract -> filter -> score -> recommend`, with node functions in `agents/loan_agent.py`. Only the final node calls the LLM, and it is injected (`build_loan_graph(llm_call=...)`) so tests can pass fakes. `utils/llm.py` wraps LangChain's `init_chat_model`, so the provider is switched purely by config; failures surface as `LLMError`. Customer free text is treated as untrusted (wrapped in `<loan_need>` tags in the prompt). Eligibility scoring is deterministic and lives in the agent nodes; the LLM only writes reasoning/ranking from the filtered candidates.

**Chat assistant** (`POST /api/chat/message`, `routes/chat.py`): one LangGraph turn per request (`agents/chat_graph.py`: `guard -> decide -> ask|recommend|tool|say|refuse -> compose`), nodes in `agents/chat_nodes.py`, tools in `agents/chat_tools.py`. State lives in the DB (`chat_conversations.intake_state`, `chat_messages`), not in LangGraph. The LLM only returns a JSON decision (`decide`); code enforces everything else: product availability, one-loan-per-type, exposure headroom, suggested amount ranges, the question cap (`CHAT_MAX_QUESTIONS`), 30-minute expiry, and a confirm-first step for `book_slot`/`cancel_booking` (the pending call is stored in `intake_state._pending`; a confirmation must repeat the identical call). `guard` refuses injection patterns and prohibited purposes before any LLM call. Tools receive the token's `user`, never an id from the LLM. The chatbot never applies for a loan: it returns a `prefill` and the UI opens `LoanApplication` with it. Tests fake the LLM via `app.dependency_overrides[get_chat_llm]`; real-LLM tests use `@pytest.mark.llm` and are off by default (`pytest -m llm` to run). Frontend: `components/ChatWidget.tsx`.

**Tests (`backend/tests/`)**: `conftest.py` gives each test a fresh in-memory SQLite DB (StaticPool) and overrides `get_db`; the `make_user` fixture signs up and logs in to return auth headers. `test_e2e_user_journey.py` covers the full flow. LLM calls should be faked, never real.

**Frontend (`frontend/src/`)**: React Router pages (`Home`, `Login`, `Dashboard`, `ProfileCreate`/`ProfileEdit`, `LoanApplication`) behind `ProtectedRoute`. `services/api.ts` holds the single axios client: it attaches the JWT from localStorage (`bankpilot_token`) and clears it on 401 (except login). Auth state is in `context/AuthContext.tsx` (context object in `auth-context.ts`, separate for react-refresh lint). Forms use react-hook-form; `utils/profileForm.ts` holds form helpers.
