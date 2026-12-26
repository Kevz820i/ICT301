# Proposal

## Why

The platform protects private user data and privileged administrator actions, but passwords alone are insufficient protection, and users need reliable sign-out on shared devices. This change delivers the MVP authentication and account-protection behavior in PRD-002 using the specified React, FastAPI, and PostgreSQL stack.

## What Changes

- Add email-and-password sign-in with generic credential errors, deactivated-account handling, and per-account throttling.
- Add optional authenticator-app TOTP for users and mandatory TOTP for administrators, including enrollment, text-key fallback, one-time backup codes, regeneration, and user self-service disablement with reauthentication.
- Allow an enrolled administrator to reset another account's two-step verification and require that account to enroll again.
- Add protected-page access control, post-authentication return routing, sign-out, inactivity and maximum session expiry, and administrator enrollment gating.
- Record the specified authentication and two-step-verification security events without storing passwords or verification codes in logs.
- Use bcrypt for password verification and persist authentication, TOTP, recovery-code, and session state in PostgreSQL.

## Capabilities

### New Capabilities
- `user-auth`: Email/password authentication, TOTP and backup-code verification, session lifecycle, access control, and related security events.

### Modified Capabilities
- None.

## Impact

- React: sign-in, second-factor, enrollment, recovery-code, security-settings, administrator reset, protected-route, and sign-out experiences.
- FastAPI: authentication and two-step-verification endpoints, authorization dependencies, rate limits, and session lifecycle handling.
- PostgreSQL: persistent session and authentication state, TOTP secret protection, one-way backup-code storage, attempt tracking, and security-event records.
- Dependencies: bcrypt password hashing and a standards-compatible TOTP implementation; QR-code generation for enrollment.
- Integration: registered-account data is expected from PRD-001; security-log presentation remains an integration with PRD-019. Administrator reset is part of PRD-021 and does not depend on PRD-004.