# Implementation Plan: [FEATURE]

**Branch**: `001-user-registration` | **Date**: 2026-12-15 | **Spec**: [spec.md](./spec.md)

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Deliver self-service user registration (PRD-001): a visitor submits name, email, and password; the system validates the input, stores a bcrypt-hashed password in the USERS table, records a SUCCESS entry in SECURITY_AUDIT_LOGS, and signs nothing in (no session until PRD-002). Technical approach: a React SPA calls a FastAPI `POST /api/auth/register` endpoint backed by PostgreSQL through SQLAlchemy, with schema changes made only through Alembic. The minimal Docker Compose stack (frontend, backend, database) runs everything on a private network. Decisions are in [research.md](./research.md); entities in [data-model.md](./data-model.md); the API in [contracts/openapi.yaml](./contracts/openapi.yaml).

## Technical Context

<!--
  ACTION REQUIRED: Replace the content in this section with the technical details
  for the project. The structure here is presented in advisory capacity to guide
  the iteration process.
-->

**Language/Version**: Python 3.15 (backend); TypeScript 7 on Node.js 26 LTS (frontend)

**Primary Dependencies**: Backend: FastAPI 0.168, Pydantic 2.14, SQLAlchemy 2.1 (async) with asyncpg 0.32, Alembic 1.20, bcrypt 5.1 (used directly, not passlib). Frontend: React 19.3, Vite 8, React Router 7.

**Storage**: PostgreSQL 19 (Compose service), USERS and SECURITY_AUDIT_LOGS tables created by Alembic migration 0001.

**Testing**: Backend: pytest with httpx AsyncClient against a real PostgreSQL test database. Frontend: Vitest with React Testing Library. End-to-end: Playwright for the registration happy path and the duplicate-email path.

**Target Platform**: Linux containers under Docker Compose (local development); HTTPS is required outside local development.

**Project Type**: Web application (React SPA frontend + FastAPI REST backend + PostgreSQL).

**Performance Goals**: Registration response within 2 seconds at p95 (spec SC-003), dominated by bcrypt cost factor 12.

**Constraints**: Passwords 12–72 UTF-8 bytes, bcrypt only, never logged or returned. Client-supplied role or status ignored. Only the backend talks to PostgreSQL; the database is on an internal Compose network with no published port. Schema changes only via Alembic. Synthetic test data only.

**Scale/Scope**: Single feature; one endpoint, one page, two tables. Expected load is low for MVP; rate limiting is deferred (see research.md R8).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **I. Scope and PRD traceability**: PASS. Delivers UI, API, migration, security controls, and tests for PRD-001 only.
- **II. Security by default**: PASS. Passwords are checked for length and hashed with bcrypt; there are no plaintext logs, and error responses are generic.
- **III. Passwords and RBAC**: PASS. Minimum 12 characters (72-byte cap per spec clarification). Salted bcrypt, cost factor 12. Client-supplied role and status are ignored; new accounts are USER and ACTIVE.
- **IV. Audit logging**: PASS with a documented limit. Successful registrations are logged to SECURITY_AUDIT_LOGS. Failed-attempt logging is deferred to PRD-019; the approved nullable `actor_id` allows it later (research.md R3).
- **V. Schema and migrations**: PASS with one approved deviation. Only the USERS and SECURITY_AUDIT_LOGS tables are created, via Alembic only. `SECURITY_AUDIT_LOGS.actor_id` is nullable, not NOT NULL as the constitution states (see Complexity Tracking).
- **VI. Delivery completeness**: PASS. This plan includes UI, API, migration, security controls, and automated tests.
- **Technology stack**: PASS. React SPA, FastAPI with Pydantic and async, PostgreSQL 19 with SQLAlchemy and Alembic, Docker Compose on an internal network, Pytest, Vitest, RTL, and Playwright.

**Initial gate result**: PASS. No violations. Unresolved items are recorded in research.md.

**Post-design re-check**: PASS. data-model.md matches the constitution's USERS and SECURITY_AUDIT_LOGS definitions. The contract has no role or status inputs. Compose exposes no database port.

## Project Structure

### Documentation (this feature)

```text
specs/[###-feature]/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)
<!--
  ACTION REQUIRED: Replace the placeholder tree below with the concrete layout
  for this feature. Delete unused options and expand the chosen structure with
  real paths (e.g., apps/admin, packages/something). The delivered plan must
  not include Option labels.
-->

```text
backend/
├── alembic.ini
├── migrations/
│   ├── env.py
│   └── versions/
│       └── 0001_create_users_and_audit_logs.py
├── app/
│   ├── main.py                  # FastAPI app factory, router registration
│   ├── config.py                # environment settings
│   ├── db.py                    # async engine and session factory
│   ├── models.py                # SQLAlchemy ORM: User, SecurityAuditLog
│   ├── schemas.py               # Pydantic request and response models
│   ├── security/
│   │   └── passwords.py         # bcrypt hash helper
│   ├── services/
│   │   └── registration.py      # validation, create user, write audit
│   └── api/
│       └── auth.py              # POST /api/auth/register
├── tests/
│   ├── unit/                    # schema validation, password helper
│   └── integration/             # endpoint tests against PostgreSQL
├── Dockerfile
└── requirements.txt

frontend/
├── src/
│   ├── pages/RegisterPage.tsx
│   ├── components/RegistrationForm.tsx
│   ├── services/authApi.ts      # calls POST /api/auth/register
│   ├── routes/guards.ts         # FR-019 redirect hook, inert until PRD-002
│   └── main.tsx
├── tests/                       # Vitest + React Testing Library
├── Dockerfile
└── package.json

e2e/
└── registration.spec.ts         # Playwright: happy path, duplicate email

docker-compose.yml               # frontend, backend, db on internal network
.env.example                     # local placeholder values only
```

**Structure Decision**: Web application with a separate `backend/` (FastAPI) and `frontend/` (React + Vite), plus a top-level `e2e/` folder for Playwright and `docker-compose.yml` at the repository root. The service layer keeps the registration rules out of the route handler so the unit and integration tests can call them directly.

## Complexity Tracking

| Principle V: `SECURITY_AUDIT_LOGS.actor_id` nullable | Approved by the user. Allows audit events for visitors with no account, which PRD-019 needs. | Keep NOT NULL and defer failed-attempt logging: rejected because the user approved the change and PRD-019 needs it. |

The constitution (`.specify/memory/constitution.md` and `docs/constitution_brief.md`) still states `actor_id` is NOT NULL. It must be amended through the constitution process so the documents match the approved schema.
