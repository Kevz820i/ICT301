# Quickstart: User Registration (PRD-001)

**Feature**: [spec.md](./spec.md) | **Contract**: [contracts/openapi.yaml](./contracts/openapi.yaml) | **Schema**: [data-model.md](./data-model.md)

This guide describes how to run and check the feature once it is implemented. It does not include code.

## Prerequisites

- Docker Desktop (Compose v2)
- Git
- Node.js 26 LTS and Python 3.15 (only for running tests outside containers)

## 1. Configure

Copy the example environment file and keep the placeholder values for local use:

```text
copy .env.example .env
```

## 2. Start the stack

```text
docker compose up --build -d
```

Services: `frontend` (React), `backend` (FastAPI), `db` (PostgreSQL 19). Only the frontend port is published to the host. The database is on the internal network.

## 3. Apply migrations

Alembic runs as part of backend startup or as an explicit command:

```text
docker compose exec backend alembic upgrade head
```

Expected: `USERS` and `SECURITY_AUDIT_LOGS` exist. No other tables are created.

## 4. Check the happy path

1. Open the registration page in the browser.
2. Enter a name, a synthetic email, and a password of at least 12 characters.
3. Submit.

Expected: the page confirms the account was created. The response matches `RegistrationResponse` (201). No session cookie is set.

Verify in the database:

```text
docker compose exec db psql -U ict301 -d ict301 -c "SELECT email, role, status, left(password_hash, 4) FROM users;"
docker compose exec db psql -U ict301 -d ict301 -c "SELECT event_type, outcome, ip_address FROM security_audit_logs;"
```

Expected: one row with `role = USER`, `status = ACTIVE`, and a password hash starting with `$2b$`. One audit row with `event_type = REGISTRATION` and `outcome = SUCCESS`.

## 5. Check the duplicate-email path

Submit the same email again, in any letter case.

Expected: 409 with "This email is already registered" on the email field. The page shows a "Sign in" link (R5). No second row is created.

## 6. Run the automated tests

```text
docker compose run --rm backend pytest
docker compose run --rm frontend npm test
docker compose run --rm e2e npx playwright test
```

Expected: all suites pass. Tests use synthetic data only.

## 7. Stop the stack

```text
docker compose down
```

Add `-v` to also remove the local database volume.
