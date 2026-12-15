# Tasks: User Registration (PRD-001)

**Input**: Design documents from `/specs/001-user-registration/`

**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/openapi.yaml, quickstart.md

**Tests**: Included. The spec (SC-001 to SC-007) and PRD-001 section 15 require automated tests. Write each test before its implementation and confirm it fails first.

**Organization**: Tasks are grouped by user story (US1 P1, US2 P2, US3 P3) so each story can be built and tested on its own.

**Scope guard**: Registration only (PRD-001). No sign-in, sessions, profile, admin, or failed-attempt audit logging.

**Known deviations (approved, see plan.md Complexity Tracking)**:
- `SECURITY_AUDIT_LOGS.actor_id` is nullable. The constitution's NOT NULL rule is not amended yet (decision 1 deferred). No CHECK constraint for it yet (decision 2 deferred).
- The password confirmation field is checked in the browser only (FR-006). The API contract (`contracts/openapi.yaml`) has no confirmation field.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: US1, US2, or US3. Only used in user story phases.
- Constrained fields cite `data-model.md` as `Entity.field` in the implementing task.

## Path Conventions

- Backend: `backend/app/`, `backend/migrations/`, `backend/tests/`
- Frontend: `frontend/src/`, `frontend/tests/`
- End-to-end: `e2e/`
- Compose: `docker-compose.yml`, `.env.example` at the repository root

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project scaffolding and dependency manifests (versions from research.md R10)

- [X] T001 [P] Create `backend/requirements.txt` pinning FastAPI 0.168.1, Pydantic 2.14.4, SQLAlchemy 2.1.10, asyncpg 0.32.0, Alembic 1.20.1, bcrypt 5.1.0, uvicorn 0.57.0, email-validator 2.4.0, pytest 9.2.0, pytest-asyncio 1.5.0, httpx 0.29.0
- [X] T002 [P] Create `frontend/package.json` pinning react and react-dom 19.3.1, react-router-dom 7.18.7, vite 8.4.3, typescript 7.0.2, vitest 5.1.2, @testing-library/react 16.3.3, msw 3.0.11, @playwright/test 1.66.0, with `test`, `build`, and `dev` scripts. Run `npm install` to create `frontend/package-lock.json`
- [X] T003 [P] Append Python, Node, Docker, and env ignore patterns to the root `.gitignore` (`__pycache__/`, `.venv/`, `node_modules/`, `dist/`, `.env`, `!.env.example`, `playwright-report/`, `test-results/`)
- [X] T004 [P] Create `backend/.dockerignore` and `frontend/.dockerignore` (`node_modules/`, `__pycache__/`, `.venv/`, `dist/`, `.env*`, `coverage/`)
- [X] T005 [P] Create `.env.example` at the repository root with placeholder values only (`POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB=ict301`, `DATABASE_URL`). No real secrets
- [X] T006 [P] Create `backend/Dockerfile` (base `python:3.15-slim`, installs `requirements.txt`, runs uvicorn on port 8000) and `frontend/Dockerfile` (base `node:26`, `npm ci`, runs the Vite dev server on port 5173)
- [X] T007 Create `docker-compose.yml` with services `db` (`postgres:19`, no `ports:` entry, healthcheck, named volume), `backend` (depends on healthy `db`), and `frontend` (depends on `backend`). Put all three on an internal network. Publish only frontend 5173 and backend 8000, bound to 127.0.0.1

**Checkpoint**: `docker compose config` validates, and the `db` service has no published port

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Database, ORM models, and migrations that every story depends on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T008 Create `backend/app/config.py` with a settings class that reads `DATABASE_URL` from the environment
- [ ] T009 Create `backend/app/db.py` with the async SQLAlchemy engine, `async_sessionmaker`, and a `get_session` FastAPI dependency (depends on T008)
- [ ] T010 Create `backend/app/models.py` with SQLAlchemy ORM classes `User` and `SecurityAuditLog`. Map `USERS.user_id`, `USERS.full_name`, `USERS.email`, `USERS.password_hash`, `USERS.role` (CHECK USER/ADMIN, default USER), `USERS.status` (CHECK ACTIVE/DEACTIVATED, default ACTIVE), `USERS.failed_login_count`, `USERS.locked_until`, `USERS.created_at`, and `USERS.last_login_at`. Map `SECURITY_AUDIT_LOGS.log_id`, `SECURITY_AUDIT_LOGS.actor_id` (nullable, approved deviation), `SECURITY_AUDIT_LOGS.target_user_id`, `SECURITY_AUDIT_LOGS.event_type`, `SECURITY_AUDIT_LOGS.outcome` (CHECK SUCCESS/FAILURE), `SECURITY_AUDIT_LOGS.reason`, `SECURITY_AUDIT_LOGS.ip_address`, and `SECURITY_AUDIT_LOGS.created_at`, as defined in `data-model.md`
- [ ] T011 Create `backend/alembic.ini` and `backend/migrations/env.py` for async migrations that read `DATABASE_URL` and use the models metadata (depends on T010)
- [ ] T012 Create `backend/migrations/versions/0001_create_users_and_audit_logs.py` (revision `0001_create_users_and_audit_logs`). It creates USERS and SECURITY_AUDIT_LOGS with the constraints in `data-model.md` (Entity tables and Migration section). Its downgrade drops SECURITY_AUDIT_LOGS before USERS (depends on T011)
- [ ] T013 Create `backend/tests/conftest.py`. It uses a dedicated `ict301_test` database, runs `alembic upgrade head` once per session, provides an httpx `AsyncClient` bound to the FastAPI app, and truncates USERS and SECURITY_AUDIT_LOGS between tests (depends on T012)
- [ ] T014 Create `backend/app/main.py` with the FastAPI app factory. The router is mounted in T021 (depends on T009)

**Checkpoint**: `docker compose exec backend alembic upgrade head` creates both tables, and `alembic downgrade base` removes them cleanly

---

## Phase 3: User Story 1 - Create a standard user account (Priority: P1) 🎯 MVP

**Goal**: A signed-out visitor submits valid details and gets a USER/ACTIVE account, a bcrypt hash, a SUCCESS audit row, and a redirect to the sign-in page.

**Independent Test**: POST a valid body to `/api/auth/register`, or submit the form in a browser. The response is 201. USERS has one row with role USER, status ACTIVE, and a bcrypt hash. SECURITY_AUDIT_LOGS has one REGISTRATION/SUCCESS row. The browser lands on the sign-in route.

### Tests for User Story 1 ⚠️ (write first; confirm they fail)

- [ ] T015 [P] [US1] Unit test in `backend/tests/unit/test_passwords.py`: the bcrypt hash verifies the original password, does not contain it, and bcrypt raises `ValueError` for input over 72 bytes, which confirms the validation guard is required (research.md R2)
- [ ] T016 [P] [US1] Integration test in `backend/tests/integration/test_register_success.py`: a valid POST returns 201 with role USER and status ACTIVE, and no password field. The USERS row stores `USERS.email` lowercased and `USERS.password_hash` as bcrypt (`$2b$12$` prefix). Exactly one SECURITY_AUDIT_LOGS row exists with `event_type` REGISTRATION, `outcome` SUCCESS, `actor_id` equal to `target_user_id` equal to the new `user_id`, a stored `ip_address`, and no password text
- [ ] T017 [P] [US1] Vitest test in `frontend/tests/RegistrationForm.test.tsx`: a valid submit calls `registerUser` once and navigates to `/sign-in` with a confirmation message
- [ ] T018 [P] [US1] Vitest test in `frontend/tests/guards.test.ts`: the FR-019 guard redirects to the workspace route when `isAuthenticated()` returns true, and renders the registration page when it returns false (research.md R7)

### Implementation for User Story 1

- [ ] T019 [P] [US1] Create `backend/app/security/passwords.py` with `hash_password(plain: str) -> str` using bcrypt with cost factor 12 (research.md R1)
- [ ] T020 [P] [US1] Create `backend/app/schemas.py` with `RegistrationRequest` (`extra="forbid"`) and `RegistrationResponse` per `contracts/openapi.yaml`. `full_name` is trimmed and 1 to 100 characters (`USERS.full_name`). `email` is trimmed, lowercased, up to 255 characters, and a valid address (`USERS.email`). `password` is 12 to 72 UTF-8 bytes and not trimmed (data-model.md USERS validation rules for `password`)
- [ ] T021 [US1] Create `backend/app/services/registration.py` with `register(session, data, client_ip)`. It sets `USERS.role` to USER, `USERS.status` to ACTIVE, and `USERS.failed_login_count` to 0, commits the user row, then writes the SECURITY_AUDIT_LOGS row in a second transaction (research.md R3). Depends on T010, T019, T020
- [ ] T022 [US1] Create `backend/app/api/auth.py` with `POST /api/auth/register` returning 201 and `RegistrationResponse`, and mount it in `backend/app/main.py` (depends on T021, T014)
- [ ] T023 [P] [US1] Create `frontend/src/services/authApi.ts` with `registerUser(body)`, which POSTs JSON to `/api/auth/register`
- [ ] T024 [US1] Create `frontend/src/components/RegistrationForm.tsx` with inputs for full name, email, password, and confirmation. On success it navigates to `/sign-in` with a confirmation message (depends on T023)
- [ ] T025 [P] [US1] Create `frontend/src/pages/RegisterPage.tsx` that renders the form, and `frontend/src/pages/SignInPage.tsx` as a placeholder route target for PRD-002
- [ ] T026 [US1] Create `frontend/src/main.tsx` and `frontend/src/App.tsx` with routes `/register` and `/sign-in`, and the FR-019 guard from `frontend/src/routes/guards.ts` (depends on T024, T025)
- [ ] T027 [P] [US1] Create `frontend/src/routes/guards.ts` with `isAuthenticated()` returning `false` and the redirect helper used by `RegisterPage` (research.md R7)

**Checkpoint**: The US1 tests pass. A valid registration creates one USER/ACTIVE account with a bcrypt hash and one SUCCESS audit row (MVP)

---

## Phase 4: User Story 2 - Clear feedback on invalid or duplicate input (Priority: P2)

**Goal**: Invalid input is refused before any row is written, with a field message that names the rule. A duplicate email (any casing) gets the 409 field message and nothing else.

**Independent Test**: Submit each invalid case in turn. Each is refused with the right status and field, no USERS row is added, and the duplicate case returns only the email message.

### Tests for User Story 2 ⚠️ (write first; confirm they fail)

- [ ] T028 [P] [US2] Parametrized integration test in `backend/tests/integration/test_register_validation.py`: a 11-character password, a 73-ASCII-byte password, and a multi-byte password over 72 bytes each return 422 with field `password` and no row. Also: a 12-character password and a 72-byte password succeed. Covers empty or whitespace-only `full_name`, `full_name` over 100 characters, `email` over 255 characters, and a malformed `email` (422 with the matching field, no row)
- [ ] T029 [P] [US2] Integration test in `backend/tests/integration/test_register_duplicate.py`: a second POST with `Alice@Example.com` when `alice@example.com` exists returns 409 with `error` email_already_registered, `field` email, and message "This email is already registered". The body has no name, role, status, or created_at. One USERS row remains
- [ ] T030 [P] [US2] Vitest test in `frontend/tests/RegistrationForm.validation.test.tsx`: a mismatched confirmation shows a mismatch message on the confirmation field. A short password shows the 12-character minimum. Password guidance is visible while typing (FR-016). A 409 response shows "This email is already registered" on the email field with a "Sign in" link

### Implementation for User Story 2

- [ ] T031 [US2] Update `backend/app/schemas.py` and `backend/app/api/auth.py` so validation errors return 422 `validation_failed` with `errors[]` of `{field, message}`, where field is one of full_name, email, password. The password message states the 12-byte minimum and 72-byte maximum (depends on T020, T022)
- [ ] T032 [US2] Update `backend/app/services/registration.py` to check for an existing email before insert, comparing the normalized `USERS.email`. Also catch the UNIQUE violation on `USERS.email` from a concurrent insert and return the same 409 `email_already_registered` response (research.md R4). Do not return any other account fields (depends on T021)
- [ ] T033 [US2] Update `frontend/src/components/RegistrationForm.tsx` with client-side checks that mirror the server rules: trimmed required fields, email format, password 12 to 72 UTF-8 bytes (using TextEncoder), and confirmation match. Show a field message for each failure, plus the password guidance text (depends on T024)
- [ ] T034 [US2] Update `frontend/src/components/RegistrationForm.tsx` to map server 422 `errors[]` to field messages and 409 to the email field with a "Sign in" link to `/sign-in` (research.md R5, depends on T033)

**Checkpoint**: The US1 and US2 tests pass. Every invalid case is refused before any row is written

---

## Phase 5: User Story 3 - Recover from system failures (Priority: P3)

**Goal**: A database or audit failure gives a generic 500 with no partial state. A retry after the audit failure gets the duplicate-email response, and exactly one account exists.

**Independent Test**: Force a database error during insert, and force an audit-write failure. Check the response body, the table counts, and the operator log. Then retry.

### Tests for User Story 3 ⚠️ (write first; confirm they fail)

- [ ] T035 [P] [US3] Integration test in `backend/tests/integration/test_register_db_failure.py`: a monkeypatched `OperationalError` on the USERS insert returns 500 with a generic `message` that contains no SQL, table, or exception text. No USERS row exists
- [ ] T036 [P] [US3] Integration test in `backend/tests/integration/test_register_audit_failure.py`: the audit write fails. The response is 500 with a generic message. The USERS row is kept. An operator log entry contains the new `user_id` and the exception class, and no password. A retry with the same body returns 409 `email_already_registered`, and exactly one USERS row exists
- [ ] T037 [P] [US3] Vitest test in `frontend/tests/RegistrationForm.errors.test.tsx`: while the request is pending the submit button is disabled and a loading indicator shows (FR-017). A 500 response shows a general error banner with no technical detail (FR-014, FR-015)

### Implementation for User Story 3

- [ ] T038 [US3] Update `backend/app/services/registration.py` and `backend/app/api/auth.py`: map SQLAlchemy errors to 500 `internal_error` with a generic message. When the audit write fails, log an operator alert with `user_id` and exception class, and keep the committed account (research.md R3). Never include exception text, passwords, or stack traces in the response (SEC-006)
- [ ] T039 [US3] Update `frontend/src/components/RegistrationForm.tsx` with a disabled submit and loading indicator while pending (FR-017), and a general error banner for 500 responses (FR-014, FR-015)

**Checkpoint**: All three stories pass their tests independently. The failure paths leave no partial state

---

## Phase N: Polish & Cross-Cutting Concerns

**Purpose**: End-to-end coverage, security checks, and documentation

- [ ] T040 [P] Create `e2e/playwright.config.ts` and `e2e/registration.spec.ts` covering the happy path (redirect to sign-in with confirmation) and the duplicate-email path (field message shown). Run against the Compose stack
- [ ] T041 [P] Confirm that the `db` service publishes no port and that the backend and frontend containers run as non-root users. Record the HTTPS requirement for non-local deployment (SEC-004) in `specs/001-user-registration/quickstart.md`
- [ ] T042 Update `specs/001-user-registration/quickstart.md` with the verified commands for the backend tests (`docker compose run --rm backend pytest`), frontend tests (`npm test`), and e2e tests
- [ ] T043 Run the quickstart validation: `docker compose up --build -d`, `docker compose exec backend alembic upgrade head`, register a synthetic user with curl, and confirm the USERS and SECURITY_AUDIT_LOGS rows. Record the results

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T001 to T006 are parallel; T007 follows T006.
- **Foundational (Phase 2)**: Depends on Setup. BLOCKS all user stories.
- **User Stories (Phase 3+)**: Depend on Foundational. Run in priority order (P1, then P2, then P3). US2 and US3 change files created in US1, so they run after US1.
- **Polish (Phase N)**: Depends on all user stories.

### Within Each User Story

- Tests are written first and must fail before implementation.
- Models and helpers before services; services before endpoints; backend before frontend integration.

### Parallel Opportunities

- Setup: T001 to T006 can run together.
- Foundational: T008 to T014 are sequential, with T009 after T008, T011 after T010, and so on.
- US1 tests T015 to T018 run together. Then T019, T020, and T023 run together. T025 and T027 run together.
- US2 tests T028 to T030 run together. US3 tests T035 to T037 run together.

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 and Phase 2
2. Phase 3 (US1)
3. Stop and validate: a valid registration creates one account and one audit row

### Incremental Delivery

1. Add US2 (validation and duplicate handling) and validate its tests
2. Add US3 (failure recovery) and validate its tests
3. Run Polish (e2e, security checks, quickstart validation)

---

## Notes

- [P] tasks touch different files and have no dependencies on incomplete tasks
- Mark each task `[X]` in this file as it completes
- Run the affected test suite after each batch; halt on a non-parallel task failure
- Do not implement anything outside PRD-001
