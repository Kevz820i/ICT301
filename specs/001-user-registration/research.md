# Research: User Registration (PRD-001)

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

Each decision below resolves a planning question from the spec clarifications or from the Technical Context.

## R1. Password hashing library

**Decision**: Use the `bcrypt` package directly (latest 5.1.0), with cost factor 12.

**Rationale**: Constitution Principle III requires salted bcrypt. `bcrypt` is actively maintained. `passlib` is unmaintained and has compatibility problems with newer bcrypt releases.

**Alternatives considered**: `passlib[bcrypt]` (rejected: unmaintained); argon2 (rejected: constitution specifies bcrypt).

## R2. Password length limit (spec clarification Q1)

**Decision**: Accept 12 to 72 UTF-8 bytes. Reject longer input with a field error on `password`. Do not trim passwords.

**Rationale**: bcrypt only uses the first 72 bytes. Rejecting longer input avoids silently weakening passwords. The byte count is checked, not the character count, so multi-byte characters are counted correctly.

**Verification needed**: Confirm the installed bcrypt version raises on inputs over 72 bytes, so the server-side check is the only guard. This is recorded as a test case in the implementation tasks.

## R3. Audit logging scope (spec clarification Q3 and Q4)

**Decision**: Write one SECURITY_AUDIT_LOGS row per successful registration: `event_type = REGISTRATION`, `outcome = SUCCESS`, `actor_id` and `target_user_id` set to the new user, `ip_address` from the request. Failed attempts are not logged in this feature.

**Rationale**: `actor_id` references USERS. A visitor with no account has no ID to record, so failed attempts cannot be logged without the schema change. The user approved making `actor_id` nullable. Failed-attempt logging itself stays deferred to PRD-019.

**Audit-write failure (Q4 answer C)**: The user row is committed first. The audit row is written in a second transaction. If that write fails, the account stays, the visitor gets a generic 500 response, and an operator alert is logged with the new `user_id` and the error (no password data). This avoids rolling back a committed account.

**Alternatives considered**: One transaction for both writes (rejected: contradicts Q4 answer C, since a failed audit would remove the account); logging failed attempts with a placeholder actor (rejected: violates the constitution's FK rules).

## R4. Duplicate email handling (spec clarification Q2)

**Decision**: 409 Conflict with a field error on `email`: "This email is already registered". Include no other account details.

**Rationale**: 409 is the standard status for a uniqueness conflict. Using 422 would mix a domain conflict with input validation. The UNIQUE constraint on `email` is the final guard for races between two requests. On `IntegrityError` for that constraint, the service returns the same 409.

**Status**: Confirmed by the user.

**Alternatives considered**: 422 (rejected: reserved for malformed input); 400 (rejected: less specific).

## R5. Retry after audit failure (conflict from spec Assumptions)

**Decision**: The backend is unchanged. The frontend shows the 409 message with a "Sign in" link to the sign-in route (a placeholder until PRD-002), so a visitor whose earlier attempt created the account is directed to sign in rather than retry.

**Rationale**: The retry response must stay the FR-004 duplicate message. Changing it would disclose account existence beyond what FR-004 already allows. The UI link resolves the conflict without an API change.

**Status**: Confirmed by the user.

## R6. Email normalization

**Decision**: Trim whitespace and lowercase the email before validation and storage. Store the normalized value only.

**Rationale**: The UNIQUE constraint then enforces case-insensitive uniqueness without a functional index. Matches spec FR-003.

## R7. FR-019 redirect for signed-in visitors before PRD-002

**Decision**: The frontend route guard calls `isAuthenticated()`, which returns `false` in this feature. No session or token is created. The guard is covered by a unit test that shows the redirect path works when the function returns `true`.

**Rationale**: Sessions are delivered in PRD-002. The hook is in place now so PRD-002 only needs to change one function.

**Status**: Confirmed by the user.

**Alternatives considered**: Omit FR-019 until PRD-002 (rejected: the spec requires it in this feature); add a session cookie now (rejected: out of scope).

## R8. Rate limiting and bot protection

**Decision**: Not implemented in this feature. Recorded as a known gap in the spec and the security backlog.

**Rationale**: The spec puts it out of scope, and the constitution assigns it to a later security feature. The request-validation layer is still strict, so abuse is limited by input rules alone for now.

## R9. Tooling and test strategy

**Decision**:
- Backend: pytest, pytest-asyncio, httpx AsyncClient, and a dedicated `ict301_test` PostgreSQL database that Alembic migrates before each run.
- Frontend: Vitest, React Testing Library, and MSW (or a fetch mock) for the API.
- End-to-end: Playwright for the happy path and duplicate-email path, run against the Compose stack.
- All data is synthetic.

**Rationale**: Matches the constitution's testing stack and PRD-001 section 15 (automated unit and integration tests, plus an end-to-end registration that produces a hashed record).

## R10. Versions

**Decision**: Latest available releases, as looked up during planning:

| Component | Version |
|-----------|---------|
| Python | 3.15.3 |
| Node.js | 26.13.0 (LTS) |
| PostgreSQL | 19 |
| FastAPI | 0.168.1 |
| Pydantic | 2.14.4 |
| SQLAlchemy (async, asyncpg driver) | 2.1.10 / asyncpg 0.32.0 |
| Alembic | 1.20.1 |
| bcrypt | 5.1.0 |
| uvicorn | 0.57.0 |
| pytest / pytest-asyncio / httpx | 9.2.0 / 1.5.0 / 0.29.0 |
| React / react-dom | 19.3.1 |
| Vite | 8.4.3 |
| React Router | 7.18.7 |
| TypeScript | 7.0.2 |
| Vitest | 5.1.2 |
| @testing-library/react | 16.3.3 |
| MSW | 3.0.11 |
| @playwright/test | 1.66.0 |

**Rationale**: The user asked for the latest available packages. Exact pins are written to `requirements.txt` and `package-lock.json` during implementation.

**Note**: TypeScript 7.0.2 is a major release. Check its compatibility with the Vite and Vitest versions during implementation.

