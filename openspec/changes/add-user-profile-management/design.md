# Design

## Context

See proposal.md for motivation and specs/user-profile/spec.md for behavior. The existing PRD-002 implementation has a SQLAlchemy `User` model, bcrypt helpers, session cookies, an authenticated `get_current_user` dependency, and CSRF protection. The current `User` model does not yet expose `name` or `last_sign_in_at`, so profile support requires a small additive migration.

## Goals / Non-Goals

**Goals:**
- Reuse the existing authenticated user and server-side session model.
- Scope every profile operation to the current authenticated account.
- Apply Pydantic validation consistently to profile and password payloads.
- Use bcrypt and revoke other sessions safely after password change.

**Non-Goals:**
- Changing role or account status.
- Deleting accounts, uploading photos, or collecting extra personal fields.
- Adding email verification or notification emails.
- Reimplementing PRD-002 two-step verification actions.

## Decisions

1. **Reuse the `User` record for profile fields.** Add `name VARCHAR(100)` and `last_sign_in_at TIMESTAMPTZ` to the existing users table with an additive Alembic migration. Keep `email`, `role`, `is_active`, `password_hash`, and TOTP fields on the same model. Existing users need a migration-safe name default or nullable interim value; registration should populate name in a separate follow-up change if existing registration data is not already available.

2. **Do not trust IDs supplied by the browser.** Expose self-profile routes such as `GET /users/me/profile` and `PATCH /users/me/profile`, deriving the owner from `get_current_user`. If a route includes a user ID, compare it with the authenticated user and return 403 before loading or mutating profile data.

3. **Split profile and password updates.** Use Pydantic request models for name/email profile changes and a separate password-change model containing current password and new password. This keeps sensitive password verification and session invalidation separate from ordinary profile edits.

4. **Apply registration-strength password rules.** Require at least 12 UTF-8 characters, reject the new password if it matches the normalized email or is a provided commonly-used-password entry, require current password verification, and require that the new password differs from the current password. Hash with the existing bcrypt helper and never log password values.

5. **Rotate the password without logging the user out.** On password change, mark every other `AuthSession` for the user revoked while retaining the session containing the authenticated request. If session identification is unavailable in a request dependency, implementation will preserve the current session ID explicitly rather than revoking all sessions accidentally.

6. **Reuse CSRF and security settings.** Sensitive email and password updates require authenticated sessions and CSRF protection. The profile security section reads current TOTP and backup-code state and links to existing PRD-002 setup/disable/regenerate endpoints instead of duplicating those actions.

## Risks / Trade-offs

- [Existing registrations do not have a name field] -> Migration may add a nullable name first, backfill from a safe fallback where possible, and enforce 2–100 characters on future updates.
- [A common-password list may not exist] -> Start with a small maintained local list for the prototype and expose a clear validation error; document that stronger breach-password checking can be added later.
- [Revoking sessions concurrently can race password change] -> Update sessions transactionally and keep the current session exception explicit.
- [Unsaved-change warning is browser-only] -> Use route-change and `beforeunload` protection, but do not treat it as a security boundary.

## Migration Plan

1. Add the profile columns with a new Alembic revision.
2. Update the SQLAlchemy model and Pydantic response/update models.
3. Deploy backend routes and frontend profile UI together.
4. Roll back UI/API changes while retaining additive columns and existing data unless an explicit migration removes them.
