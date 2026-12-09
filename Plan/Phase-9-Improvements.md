# Phase 9: Improvements and Hardening

**Goal:** close the correctness gaps found in review, make recommendations better and auditable, and start on the unbuilt parts of the loan journey (status tracking).

**Status:** proposed. Nothing here is implemented yet.

**Ground rules**
- Test first: each task adds or updates tests in `backend/tests/` before or with the change. LLM calls are always faked.
- After each stage: `cd backend && pytest`, and for frontend changes `cd frontend && npm run lint && npm run build`.
- One commit per stage so each can be reverted alone.
- Items marked **Verify** rest on code I have not read (schemas, `dependencies.py`, `Dashboard.tsx`, the tests). Read those files before starting that task.

---

## Stage order and dependencies

```
A Quick fixes ─┐
               ├─► B Shared eligibility ─► C Persist recommendations ─► D Better scoring
               │                                                         │
               └─► F Reliability (independent, can run any time)         ▼
                                                              E Status lifecycle ─► G Tests/CI (throughout)
```

A, B and F can start immediately. C needs B. D should follow C so scoring changes are stored and comparable. E needs the role dependency from F2.

---

## Stage A: Quick fixes (about 1 hour)

| # | Task | File | Done when |
|---|------|------|-----------|
| A1 | Remove duplicate `IntegrityError` import and the duplicate `_already_exists` definition | `backend/app/routes/profiles.py` | `pytest tests/test_profiles_api.py` passes; each name defined once |
| A2 | Make `.env.example` match `config.py`: replace `CLAUDE_API_KEY` with `LLM_PROVIDER`, `LLM_MODEL`, `LLM_API_KEY`, `LLM_BASE_URL`, `LLM_TIMEOUT_SECONDS`. Add a comment that no key means rule-based fallback. | `backend/.env.example` | Every field in `Settings` appears in the example |
| A3 | Handle unexpected agent failures in `/recommend`. Wrap `agent.invoke` in try/except. Log the exception, return 503 with a clear message. | `backend/app/routes/loans.py` | New test: patched agent raising `RuntimeError` gives 503, not an unhandled 500 |
| A4 | Fix `CLAUDE.md` if any commands change in later stages | `CLAUDE.md` | Matches reality |

**Decision:** in A3, 503 with an error, or degrade to rule-based results? Recommend 503: the LLM step already degrades by itself, so anything reaching the route handler is a real bug and should be visible.

---

## Stage B: Shared eligibility rules (about 3 hours)

**Problem:** `/apply` checks only amount and tenure. Income and credit score are checked only inside the agent's `filter` node, so a direct API call bypasses them.

### Tasks

**B1. Create `backend/app/utils/eligibility.py`** (pure functions, no DB, no HTTP).
```python
@dataclass(frozen=True)
class EligibilityResult:
    eligible: bool
    reasons: list[str]            # human-readable reasons for rejection
    credit_score_unverified: bool

def check_eligibility(product: dict, amount: float, income: float,
                      cibil: int | None) -> EligibilityResult: ...
```
Move the three rules from `filter_products` into it (amount range, income minimum, credit minimum, with the no-score exception). Return **reasons**, such as "Income 200,000 is below the 300,000 required".

**B2. Refactor `filter_products`** in `agents/loan_agent.py` to call `check_eligibility`. Its behaviour must not change. The existing `test_loan_agent_nodes.py` tests are the safety net, so run them before and after.

**B3. Enforce in `/apply`** (`routes/loans.py`):
- Build the product dict with `product_to_state` and the profile dict with `profile_to_state`.
- Call `check_eligibility`. If ineligible, return 400 (or 422) with `{"detail": "Not eligible", "reasons": [...]}`.
- Keep the existing amount and tenure checks.

**B4. Surface reasons in the UI.** `LoanApplication.tsx` already stores per-product apply errors. Make `getErrorMessage` in `services/api.ts` handle the `reasons` list, or show it in the card.

### Tests (new)
- Unit: each rule alone, the no-credit-score case, income `None` and `0`, product without income requirement, boundary values (amount exactly at min and max).
- API: apply with low income, low score and amount out of range each give 400 with reasons. Apply when eligible still gives 201. Apply with no score is allowed.
- Parity test: for a grid of customers and products, `check_eligibility` agrees with what `filter_products` keeps.

### Decisions to confirm
- **Unverified credit score at apply time:** allow (consistent with recommend) or block? Recommend allow, because the customer was already warned. Mark the application for officer review once Stage E exists.

---

## Stage C: Persist recommendations (about 4 hours)

**Problem:** recommendations are returned and discarded. `ApplicationSuggestion` requires a non-null `application_id`, so it can't hold a recommendation made before the application exists. **Verify** the model and migration state before choosing.

### Design
Add two tables and keep `ApplicationSuggestion` for the post-apply link:

- `recommendation_runs`: `run_id`, `profile_id`, `loan_need`, `loan_amount`, `reasoning_trace` (JSON text), `used_fallback` (bool), `model_name`, `created_at`
- `recommendation_items`: `item_id`, `run_id`, `product_id`, `rank`, `eligibility_score`, `reasoning`, `credit_score_unverified`

### Tasks
- **C1.** Add the models and register them in `models/__init__.py`. Add DB helper functions in `utils/db_helpers.py` following the existing style (`save`, getters).
- **C2.** Have the agent return `used_fallback` (set in the `except` branch of `generate_recommendations`). Add it to the state and the trace-derived output.
- **C3.** `/recommend` saves a run and returns `run_id` in the response. Update `RecommendResponse` in `schemas/loan.py` and the TS type in `services/api.ts`.
- **C4.** `/apply` accepts optional `recommendation_run_id`. If it is given and belongs to this user's profile, create an `ApplicationSuggestion` from the matching item. Ignore or 404 on a run owned by another user, using the same "never probe IDs" rule as profiles.
- **C5.** Frontend sends `run_id` when applying.
- **C6.** Optional: `GET /api/loans/recommendations` for history.

### Tests
- A run and its items are stored with correct ranks.
- `used_fallback` is true when the fake LLM raises.
- Apply with a valid run creates a suggestion. Another user's run ID creates none and leaks nothing.
- Existing e2e journey still passes.

### Schema change handling
Alembic has no migrations yet, so do **F1 first** (or at least generate the baseline) to avoid hand-editing databases.

---

## Stage D: Better recommendation quality (about 1 to 2 days)

Each item is independent. Do them in this order.

**D1. Move scoring weights to config.** Put the 40/40/20 split, the 0.5 floors, `MAX_CANDIDATES` and `MAX_RECOMMENDATIONS` in one `ScoringConfig` dataclass in `agents/`. This also makes tests clearer. No behaviour change, so existing score tests must still pass.

**D2. Affordability (EMI) check.**
- Add `calculate_emi(principal, annual_rate_pct, months)` to a util.
- In scoring, use the product's `min_interest_rate` (or a personalised rate, see D4) and a default tenure (the product's midpoint, or a request field).
- Compute `emi / (annual_income / 12)`. Penalise above about 40%, and filter out above about 60% (thresholds in config).
- Add the EMI to the recommendation output and the LLM prompt.
- **Decision:** thresholds are policy choices, so confirm them with whoever owns the business rules. Use 40/60 as placeholders.

**D3. Intent matching.**
- Add a `loan_type_hint` step before `filter`. Start with keyword rules ("car", "bike" map to auto; "house", "flat" map to home; "study", "college" map to educational; "shop", "business" map to business), with the LLM as an optional upgrade.
- Give matching types a score bonus (for example +15) and apply it **before** the top-5 cut.
- Add a node to the graph: `extract → classify_intent → filter → score → recommend`. Update `loan_graph.py` and `test_loan_graph.py`.
- Keep the LLM as the final judge. Matching only fixes the cut.

**D4. Personalised rate.** Interpolate within `[min_rate, max_rate]` using credit headroom (higher score gives a lower rate). With no score, use the top of the range. Label it "indicative" in the UI.

**D5. Use employment type.** A small stability adjustment in scoring, configurable. Only add this if the business confirms the rule. Otherwise leave it out rather than invent policy.

**D6. Structured LLM output.** Replace "reply with JSON" and the bracket parsing with `llm.with_structured_output(PydanticModel)`.
- Add a method to `utils/llm.py`. Keep the current text path as a fallback for providers that lack support.
- Keep the **candidate-ID validation**, because it is the real safety net.
- **Verify** that the pinned `langchain==0.3.25` supports this on your provider.

**D7. Retry once** on transient `LLMError` before falling back. Keep the total within the 30 s timeout, or raise the timeout deliberately.

### Evaluation set (do this before D2 to D4)
Create `backend/tests/fixtures/customers.json` with about 10 customers (low and high income, no score, boundary cases) and the expected top product per case. Add a test that runs the graph with a fake LLM and asserts the **rule-based** ranking. Changes to weights then show up as failing tests.

---

## Stage E: Application status lifecycle (about 1 to 2 days)

Currently applications only ever reach `submitted`. The enum already has `draft`, `under_review`, `approved`, `rejected`, `disbursed`.

### Tasks
- **E1. Transition rules.** Define allowed transitions in one place:
  `submitted → under_review → approved | rejected`, and `approved → disbursed`. Reject anything else with 409.
- **E2. Status history.** New table `application_status_history` (`application_id`, `from_status`, `to_status`, `changed_by`, `note`, `created_at`). Write a row on every change, including the initial `submitted`.
- **E3. Role guard.** Add `require_role(UserType.OFFICER, UserType.ADMIN)` in `dependencies.py` (**Verify** the existing `get_current_user`). Today every user is a customer.
- **E4. Officer endpoints** (new `routes/officer.py`):
  - `GET /api/officer/applications?status=` lists all applications
  - `PATCH /api/officer/applications/{id}/status` with `{status, note}`
- **E5. Customer view.** `GET /api/loans/applications/{id}` returns the application with its history. Owner only (404 otherwise).
- **E6. Seeding.** Add an officer user to `seed_data.py` (or a script) so the flow can be tried. Read the password from env, not hard-coded.
- **E7. Frontend.** Show a status timeline on the dashboard (**Verify** the current `Dashboard.tsx`). An officer page is optional and can come later.
- **E8. Optional:** a customer can withdraw a `submitted` application.

### Tests
- Valid and invalid transitions, history rows written, customers get 403 on officer endpoints, officers see all applications, a customer sees only their own.

---

## Stage F: Reliability and security (can run any time, about 1 day)

- **F1. Alembic baseline.**
  - Make `alembic/env.py` import `app.models` and use `settings.DATABASE_URL`. **Verify** its current state.
  - `alembic revision --autogenerate -m "baseline"` against an empty database.
  - Replace the `create_all` call in `init_db.py` with `alembic upgrade head`. Keep `create_all` in test fixtures.
  - Document in `CLAUDE.md`.
- **F2. Config hardening.**
  - Make CORS origins a setting (`CORS_ORIGINS`) instead of the hard-coded localhost value.
  - In non-development environments, refuse to start if `JWT_SECRET_KEY` is short or a known placeholder.
- **F3. Rate limiting** on `/api/auth/login` and `/api/loans/recommend` (for example `slowapi`). The recommend endpoint costs an LLM call each time.
- **F4. Token lifetime.** Add a refresh token or sliding session. Until then, at least show a "session expired" message in the frontend interceptor instead of silently clearing the token.
- **F5. Observability.**
  - Log per recommendation: latency, provider and model, `used_fallback`, number of candidates.
  - Do **not** log the customer's free text or income in plain logs.
- **F6. Postgres readiness.** Test the schema against Postgres (for example in CI) before any real deployment, since SQLite is lenient about types.

---

## Stage G: Testing and CI (ongoing)

- **G1. Frontend tests.** Add Vitest and React Testing Library. Start with `ProtectedRoute`, the loan form (validation, apply flow with a mocked `apiClient`) and the `getErrorMessage` helper.
- **G2. Generated API types.** Generate `services/api.ts` types from FastAPI's `/openapi.json` (for example `openapi-typescript`), replacing the hand-copied interfaces.
- **G3. CI.** A GitHub Actions workflow with two jobs: backend (`pip install`, `pytest`) and frontend (`npm ci`, `lint`, `build`, `test`).
- **G4. Coverage target** for the eligibility and scoring modules, since they carry the business logic.

---

## Acceptance checklist for the phase

- [ ] A user cannot apply to a product they are ineligible for, via UI or direct API call
- [ ] Every recommendation run is stored, with fallback usage recorded
- [ ] An application moves through statuses with an audit trail, driven by an officer role
- [ ] The scoring includes affordability and intent matching, covered by the evaluation fixtures
- [ ] A fresh clone can run migrations and the seed script, then pass `pytest`
- [ ] CI runs backend and frontend checks on every push
- [ ] `.env.example` and `CLAUDE.md` match the code

## Open questions for you

1. **EMI/affordability thresholds (D2):** are 40% and 60% of monthly income acceptable placeholders?
2. **Unverified credit score on apply (B):** allow with a flag, or block?
3. **Scope of E:** is the officer role in scope now, or is customer-only status display enough?
4. **Hosting target for Phase 8:** this decides how much of F6 (Postgres) is needed.

## Risks

- **Scoring changes shift results** for existing users. The evaluation fixtures and trace output make the change visible. Don't change weights and structure in the same commit.
- **Schema changes without migrations** are the biggest process risk. Do F1 before C and E.
- **Business rules are invented.** Thresholds and weights are engineering placeholders, not bank policy. Say so in the UI wording and in the docs.
