# Proposal

## Why

Signed-in users need a self-service place to view and update their personal details and password without requiring administrator support. PRD-003 also requires strict ownership boundaries so profile data cannot be viewed or changed by another person.

## What Changes

- Add a signed-in "My profile" page showing name, email, role, account-created date, and last-sign-in time.
- Add Pydantic-validated profile updates for name and email, with 403 ownership enforcement.
- Add a separate password-change form requiring the current password, a 12-character registration-strength password, and a different password than the current one.
- Hash replacement passwords with bcrypt and end all other sessions while preserving the current session.
- Add clear success/error messages and unsaved-change warnings in the React profile experience.
- Include read-only role/status display and security-section links to existing PRD-002 two-step verification actions.

## Capabilities

### New Capabilities
- `user-profile`: Own-profile viewing and editing, password changes, session invalidation for password changes, and profile/security UI behavior.

### Modified Capabilities
- None.

## Impact

- Backend: FastAPI owner-scoped profile and password endpoints, Pydantic update/change schemas, bcrypt password updates, uniqueness checks, and session revocation.
- Frontend: React Profile page and Change Password form with validation, success/error feedback, and unsaved-change warning.
- PostgreSQL: reuse the `users` table and add profile fields such as `name`, `last_sign_in_at` if not already present, plus an Alembic migration/updated model.
- Security: profile routes derive ownership from the authenticated session; requested IDs belonging to another user return 403 and are suitable for security logging.
