# Tasks

## 1. Data and validation

- [x] 1.1 Add `name` and `last_sign_in_at` profile fields to the existing `User` model and Alembic migration; verify a clean migration and schema check succeed.
- [x] 1.2 Add Pydantic profile-update and password-change payload validation; verify name, email, password length, password-email, common-password, and confirmation rules are tested.

## 2. Backend

- [x] 2.1 Add self-profile GET/PATCH endpoints and 403 ownership enforcement; verify users can view/edit only themselves and cross-user attempts are refused.
- [x] 2.2 Add password change with current-password verification, bcrypt hashing, and other-session revocation; verify the current session survives and passwords never appear in logs.

## 3. Frontend

- [ ] 3.1 Add a React My Profile page with read-only role/status/security details and editable name/email sections; verify success and field errors render clearly.
- [ ] 3.2 Add a separate Change Password form with strength feedback and clear success/error messages; verify mismatched, weak, and valid submissions.
- [ ] 3.3 Add unsaved-change warning and security-section links to existing TOTP actions; verify leave-navigation behavior and working links.

## 4. Verification

- [ ] 4.1 Add backend ownership/password/session tests and frontend profile-flow tests; verify pytest and Vitest pass for profile and password scenarios.
