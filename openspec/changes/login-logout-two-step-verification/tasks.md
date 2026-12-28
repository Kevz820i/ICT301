# Tasks

## 1. Account contract and persistence

- [x] 1.1 Align the PRD-001 account lookup, role/status fields, and registration password hashes with bcrypt; verify tests cover active and deactivated accounts and the stored hash format.
- [x] 1.2 Add additive PostgreSQL migrations for TOTP state, backup-code hashes, pending challenges, sessions, and failed-attempt tracking; verify migrations apply to a clean database and the current schema.
- [x] 1.3 Add configuration for the external TOTP encryption key and auth cookie settings; verify startup rejects missing production secrets and a test encrypt/decrypt round-trip succeeds.

## 2. Password sign-in and pending verification

- [x] 2.1 Implement FastAPI password sign-in with bcrypt verification, generic invalid-credential responses, deactivated-account handling, and safe return destinations; verify endpoint tests cover each outcome without account enumeration.
- [x] 2.2 Implement atomic per-account rolling failure counters and 15-minute pauses, including equivalent tracking for unknown emails; verify boundary tests for five failures, the pause period, and reset behavior.
- [x] 2.3 Create five-minute pending challenges for accounts requiring TOTP without granting authenticated access; verify tests reject private API access with a pending challenge and expire it after five minutes.

## 3. TOTP enrollment and recovery

- [x] 3.1 Implement pending TOTP enrollment with a QR provisioning value, equivalent text key, and code confirmation before activation; verify setup tests for valid, invalid, and abandoned enrollment.
- [x] 3.2 Implement six-digit TOTP verification, narrow clock-drift handling, replay prevention, and cancellation after five consecutive wrong codes; verify tests include concurrent/reused-code and failure-limit cases.
- [x] 3.3 Implement ten cryptographically random backup codes, one-time display, atomic use, and set regeneration; verify tests prove codes are stored as hashes, work once, and old sets are invalidated.
- [x] 3.4 Enforce role-specific MFA rules and self-service disablement requiring password plus current code; verify user/admin tests cover enrollment gating and that administrators cannot disable TOTP.
- [x] 3.5 Add administrator-assisted verification reset by account email, atomically invalidating the target's old setup, codes, challenges, and sessions and requiring re-enrollment; verify administrator-only access, self-reset refusal, audit recording, and re-enrollment gating.
- [x] 3.6 Add an administrator reset action to the existing security experience without PRD-004; verify access, success, and error handling.

## 4. Sessions and authorization

- [x] 4.1 Implement hashed opaque server-side sessions in PostgreSQL, secure cookie issuance, CSRF protection, and backend authorization dependencies; verify tests reject missing, invalid, and cross-site unsafe requests.
- [x] 4.2 Enforce 30-minute idle and eight-hour absolute expiry, session revocation on sign-out, and no-cache headers for private responses; verify tests cover expiry boundaries, immediate logout, and private-route denial afterward.

## 5. React authentication experience

- [x] 5.1 Build sign-in and second-factor screens with generic errors, backup-code selection, and requested-page return; verify component/route tests cover password-only and two-step sign-in flows.
- [x] 5.2 Build TOTP enrollment and security settings with QR/text-key access, one-time backup-code reveal, remaining-code warning, and user disable confirmation; verify tests cover enrollment confirmation and user/admin control differences.
- [x] 5.3 Add protected-route redirects, authentication-state refresh, sign-out from shared navigation, and session-expiry messaging; verify tests cover redirect restoration and signed-out browser navigation behavior.

## 6. Security events and integrated verification

- [x] 6.1 Confirm the PRD-019 event interface and emit PRD-002 sign-in, pause, MFA, backup-code, and sign-out events without secrets; verify event tests assert required events and absence of passwords, codes, provisioning values, and tokens.
- [x] 6.2 Confirm whether frontend and API are deployed on the same site, then validate cookie, CORS, and CSRF settings for the actual topology; verify a browser integration test completes sign-in, second factor, protected access, and logout over the configured origins.
- [x] 6.3 Document required environment secrets, migration/deployment order, admin recovery dependency, and rollback behavior; verify the documented setup matches the application configuration and can be followed in a clean environment.