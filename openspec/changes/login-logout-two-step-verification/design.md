# Design

## Context

See proposal.md for motivation and specs/user-auth/spec.md for required behavior. The design integrates with PRD-001 account registration and PRD-019 security logging. PRD-021 administrator reset is included in this change, independently of optional PRD-004.

## Goals / Non-Goals

**Goals:**
- Keep password, second-factor, and fully authenticated states distinct so no protected access is granted early.
- Store only durable session and verification state needed for the PRD behavior, with secrets protected if the database is copied.
- Make sign-in throttling, TOTP replay prevention, logout, and expiry reliable across application instances.

**Non-Goals:**
- Email password reset, social sign-in, SSO, SMS verification, trusted devices, and global sign-out of other devices.
- The security-log browsing interface, which belongs to PRD-019, and administrator self-recovery after loss of all verification methods.

## Decisions

1. **Use bcrypt for account passwords.** Registration and authentication share one password-hash contract: store bcrypt hashes, verify submitted passwords with a maintained bcrypt implementation, and never store or log plaintext passwords. This follows the requested stack and avoids reversible password storage. Existing account records and PRD-001 must be checked before implementation; this workspace has no account schema to verify.

2. **Use standard authenticator-app TOTP.** Generate a cryptographically random secret and use RFC 6238-compatible six-digit codes with a 30-second period. Allow a narrow clock-skew window and persist the last accepted time step so an accepted code cannot be replayed. Enrollment secrets remain pending until the user confirms a code. Show the provisioning QR and equivalent text key only during setup. A standards-compatible TOTP library is preferred over custom cryptography.

3. **Protect secrets differently according to their use.** Encrypt TOTP secrets at rest using an application-managed key kept outside PostgreSQL; the server must recover the secret to verify codes. Generate backup codes with a cryptographically secure random source, display each set only once, and store one-way hashes because the server only needs to compare and consume them. Consume a backup code and issue the authenticated session atomically.

4. **Use server-side opaque sessions in PostgreSQL.** After all required factors pass, issue a high-entropy random token in an HttpOnly, Secure, SameSite cookie and store only its hash with account, creation, last-activity, and expiry state. Enforce the 30-minute idle and eight-hour absolute limits on the backend, revoke the record on logout, and prevent browsers or intermediaries from caching authenticated responses. This makes revocation and limits consistent across FastAPI instances; a self-contained JWT would complicate immediate logout and idle expiry.

5. **Represent password success as a short-lived pending challenge.** For accounts requiring TOTP, password verification creates a server-side challenge that expires after five minutes and grants no authenticated session. The TOTP or backup-code endpoint consumes that challenge and creates a session only after successful verification. This avoids treating a password-only state as an authenticated browser session.

6. **Make throttling and one-time operations atomic in PostgreSQL.** Track rolling failed attempts and pause-until state per account; use a keyed digest of normalized unknown email addresses for equivalent throttling without storing submitted email values unnecessarily. Update attempt counters, TOTP last-used step, backup-code consumption, and session creation in transactions to avoid races between workers. Apply a request-level rate limit as an additional abuse control without changing the account-based PRD limits.

7. **Keep the browser credential out of React storage.** React calls FastAPI with cookie credentials and uses an authentication-state endpoint to refresh UI state; it does not store bearer credentials in localStorage. Unsafe cookie-authenticated requests require CSRF protection. Deploy the frontend and API on the same site where practical; if cross-origin deployment is required, configure an explicit credentialed CORS origin and compatible cookie policy rather than wildcard origins.

8. **Separate authentication event recording from secret handling.** Emit the PRD-002 event types to the PRD-019 security-log boundary after the corresponding operation succeeds or fails. Log account/event identifiers and timestamps only; never log passwords, TOTP values, backup-code values, provisioning URIs, or session tokens. Event-writing failures must not turn a rejected authentication attempt into an accepted one; successful security-sensitive operations should report logging failures for operational monitoring.

9. **Provide administrator-assisted reset.** An authenticated administrator who has completed two-step verification can reset another account using a small in-app action by account email; self-reset is not permitted. Atomically invalidate the target's authenticator setup, backup codes, pending challenges, and active sessions, record the reset without secrets, and require the target to enroll again before accessing protected features. No PRD-004 account-management interface is required.

## Risks / Trade-offs

- [TOTP encryption key is unavailable or rotated incorrectly] -> Keep it in the deployment secret manager, document backup/rotation, and verify decryption before rollout; never place it in the database.
- [Concurrent requests accept a code or backup code twice] -> Use database transactions and uniqueness/conditional updates for time-step and code consumption.
- [Clock drift causes legitimate TOTP failures] -> Synchronize server clocks and use only a narrow documented validation window.
- [Cross-origin cookie configuration weakens CSRF or session protection] -> Prefer same-site deployment, enforce CSRF checks, use explicit CORS origins, and require HTTPS in production.
- [PRD-001 account/password schema differs from this design] -> Verify registration's bcrypt hash format and account status/role fields before implementing authentication; make any compatibility migration explicit and never migrate by retrieving plaintext passwords.
- [Mandatory administrator TOTP creates lockout risk] -> Another enrolled administrator can reset an account after verifying the person's identity. A separate recovery path for loss of every administrator's verification methods remains an operational dependency.

## Migration Plan

1. Confirm the PRD-001 account schema and bcrypt hash contract; add additive PostgreSQL migrations for TOTP state, hashed backup codes, pending challenges, sessions, attempt tracking, and security-event integration as required.
2. Configure the TOTP encryption key and HTTPS cookie settings before enabling authentication routes. Deploy API and React sign-in flows together, initially validating user enrollment and session behavior.
3. Enforce administrator enrollment with the PRD-021 administrator-assisted reset path; preserve the PRD rule that administrators cannot disable TOTP. Document the separate all-administrators-locked-out recovery dependency.
4. Roll back by disabling the new routes/feature flag and reverting application code while retaining additive tables and encrypted user state. Do not drop session or TOTP data as part of rollback; invalidate sessions only through a deliberate operational action.

## Open Questions

- Confirm whether the deployment can serve React and FastAPI on the same site; this affects the exact cookie and CORS configuration, not the authentication contract.
- Confirm the PRD-019 event-writing interface and availability expectations when that integration is implemented.