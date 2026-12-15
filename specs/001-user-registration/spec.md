# Feature Specification: User Registration

**Feature Branch**: `001-user-registration` (not created; no git hook ran)

**Created**: 2026-12-15

**Status**: Draft

**Source PRD**: [PRD-001-user-registration.md](../../docs/prds/PRD-001-user-registration.md)

**Input**: User description: "Read docs/prds/PRD-001-user-registration.md and specify user registration only. Do not implement code yet. Include validation rules, security requirements, acceptance criteria, and explicit exclusions."

## Clarifications

### Session 2026-12-15

- Q: Should passwords longer than 72 bytes be handled? → A: A. Reject them with a clear message (bcrypt ignores bytes beyond 72, so accepting them would silently weaken the password).
- Q: How should a registration with an already-registered email be answered? → A: A. Show a field message stating the email is already registered, with a client-error status, and disclose no other account details.
- Q: Which registration events are written to the security audit log? → A: B. Successful registrations only; logging of failed attempts is deferred to PRD-019, because the audit table requires an acting user and a failed visitor has none.
- Q: If the audit entry cannot be written after the account is created, what should the visitor see? → A: C. Keep the account, show a server error, and alert operators. Note: a retry then hits the duplicate-email rule, so planning must define how that retry is answered.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create a standard user account (Priority: P1)

A new visitor who is not signed in provides their full name, email address, password, and password confirmation, and receives a standard user account so they can access phishing detection tools.

**Why this priority**: Registration is the entry point to the platform. No other user-facing feature (login, scans, learning resources, dashboards) can be used without an account.

**Independent Test**: Submit a valid registration form from a signed-out browser session. The account is created, the user is sent to the sign-in screen, and a record exists with role USER, status ACTIVE, and a hashed (not plain-text) password.

**Acceptance Scenarios**:

1. **Given** an unauthenticated visitor on the registration page, **When** they submit a valid full name, unused email address, a password of at least 12 characters, and a matching confirmation, **Then** a standard user account is created with role USER and status ACTIVE.
2. **Given** a successful registration, **When** the account is created, **Then** the visitor is shown a confirmation and routed to the sign-in screen.
3. **Given** a successful registration, **When** the account is created, **Then** the stored password is an irreversible salted hash and the plain-text password is not stored anywhere.
4. **Given** a successful registration, **When** the account is created, **Then** a REGISTRATION event is recorded in the security audit log with the outcome SUCCESS and the client's IP address, and the audit entry contains no password.

---

### User Story 2 - Receive clear feedback on invalid or duplicate input (Priority: P2)

A visitor who submits invalid data (malformed email, short password, mismatched confirmation, or an email already in use) is told exactly what to fix without the form being silently rejected or exposing private account information.

**Why this priority**: Without clear validation, visitors cannot complete registration. Duplicate-email handling must also avoid revealing whether an address belongs to an existing account beyond what the rules require.

**Independent Test**: Submit each invalid case in turn. Each attempt is refused, no account is created, and the message shown matches the rule that failed.

**Acceptance Scenarios**:

1. **Given** a password of fewer than 12 characters, **When** the visitor submits the form, **Then** registration is refused before any account is created and the password field shows a message stating the minimum length.
2. **Given** an email address already registered (in any letter casing), **When** the visitor submits the form, **Then** registration is refused with the field message "This email is already registered" and a client-error status, and no other account details are disclosed (such as name, role, or status).
3. **Given** a password and confirmation that do not match, **When** the visitor submits the form, **Then** registration is refused and the confirmation field shows a mismatch message.
4. **Given** an email value that is not a valid email format, **When** the visitor submits the form, **Then** registration is refused and the email field shows a format message.
5. **Given** any required field left empty, **When** the visitor submits the form, **Then** registration is refused and each empty field is identified.

---

### User Story 3 - Recover gracefully from system failures (Priority: P3)

A visitor whose registration cannot be completed because of a temporary service or database problem sees a friendly error and can retry without losing a valid account or creating a duplicate.

**Why this priority**: Important for reliability and user trust, but it affects fewer visitors than the core path and validation rules.

**Independent Test**: Simulate a database outage during submission. The visitor sees a generic error message, no partial account exists, and a retry after recovery succeeds once.

**Acceptance Scenarios**:

1. **Given** the database is unavailable during submission, **When** the visitor submits a valid form, **Then** the visitor sees a user-friendly error message, no account is created, and the request is answered with a server-error status.
2. **Given** a submission failed due to a system error, **When** the visitor retries with the same valid details, **Then** exactly one account is created.

---

### Edge Cases

- Email differs only by letter casing from an existing account (for example `Alice@Example.com` vs `alice@example.com`): treated as a duplicate.
- Email has leading or trailing spaces: spaces are removed before validation and duplicate checks.
- Password is exactly 12 characters: accepted. Password of 11 characters: rejected.
- Password contains spaces or non-ASCII characters: accepted as long as the length rules are met (12 characters minimum, 72 bytes maximum); no other character-class rules are applied (see Assumptions).
- Password of 73 bytes or more (for example 73 ASCII characters, or fewer characters that use multi-byte UTF-8): rejected with a message stating the 72-byte maximum.
- Full name contains only whitespace: rejected as empty.
- Full name longer than 100 characters, or email longer than 255 characters: rejected with a length message.
- Two identical submissions arrive at the same moment (double-click or retry): only one account is created; the second receives the duplicate-email response.
- Submission with a client-supplied role or status (for example `role=ADMIN`): ignored; the account is still created as USER/ACTIVE. Self-registration can never produce an ADMIN account.
- Visitor is already signed in and opens the registration page: redirected to their main workspace (per PRD-001 user roles).
- Audit log write fails after the account is created: see Assumptions for the chosen behaviour.
- Password and confirmation are present but the password appears in an error message, log line, or browser URL: must never happen.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST provide a registration form collecting full name, email address, password, and password confirmation.
- **FR-002**: System MUST validate that the email address follows a valid email format before any account is created.
- **FR-003**: System MUST normalise email addresses by removing leading/trailing whitespace and converting to lower case before validation, storage, and duplicate checks.
- **FR-004**: System MUST reject a registration whose email address already belongs to an account, comparing case-insensitively, by showing the message "This email is already registered" on the email field with a client-error status. The response MUST NOT disclose any other details of the existing account (name, role, status, lock state, or creation date).
- **FR-005**: System MUST enforce a password length of at least 12 characters and no more than 72 bytes (UTF-8 encoded), and reject any password outside that range before any account is created. The rejection message MUST state the applicable limit.
- **FR-006**: System MUST require the password confirmation to exactly match the password, and reject the submission otherwise.
- **FR-007**: System MUST require full name, email address, password, and password confirmation to be non-empty after trimming whitespace.
- **FR-008**: System MUST limit full name to 100 characters and email address to 255 characters.
- **FR-009**: System MUST store the password only as an irreversible, salted, adaptive hash (bcrypt, per the project constitution) and MUST NOT store, return, or log the plain-text password.
- **FR-010**: System MUST assign role USER and status ACTIVE to every self-registered account, ignoring any client-supplied role or status value.
- **FR-011**: System MUST create each account with a unique identifier, full name, normalised email, password hash, failed-login count of zero, and creation timestamp.
- **FR-012**: System MUST record a REGISTRATION event with outcome SUCCESS in the security audit log for each successful registration, including the new account as actor and the client IP address, but without any password data. Failed registration attempts are not recorded by this feature (see Clarifications and Scope).
- **FR-013**: System MUST show a confirmation to the user after successful registration and route them to the sign-in screen.
- **FR-014**: System MUST show field-level validation messages that identify which rule failed, and a general error banner for failures that are not tied to a single field.
- **FR-015**: System MUST respond to validation failures with a client-error status and to internal failures (such as database unavailability) with a server-error status, each with a user-friendly message and no technical detail.
- **FR-016**: System MUST show a password strength guidance message on the registration form while the visitor types a password.
- **FR-017**: System MUST show a loading indicator while a registration request is in progress and prevent duplicate submission while it is pending.
- **FR-018**: System MUST provide a link from the registration page to the sign-in page.
- **FR-019**: System MUST redirect visitors who are already signed in away from the registration page to their main workspace.

### Security Requirements

- **SEC-001**: Passwords MUST never be persisted in plain text, written to application logs, included in API responses, or included in audit log entries.
- **SEC-002**: Registration MUST NOT allow a visitor to create an ADMIN account or choose any role other than USER.
- **SEC-003**: Duplicate-email responses MUST NOT reveal any account attributes (name, role, status, lock state, or creation date). The fact that an email is registered is disclosed by design, as clarified in the Clarifications section.
- **SEC-004**: Registration MUST be performed over HTTPS for all traffic outside local development.
- **SEC-005**: Every successful registration MUST produce exactly one audit entry, and no audit entry may contain a password. Failed registration attempts are not audited by this feature; auditing them is deferred to PRD-019 and requires an approved change to the audit table so it can hold entries without an acting user.
- **SEC-006**: Error messages MUST NOT expose stack traces, database errors, schema names, or internal identifiers.
- **SEC-007**: The raw password value MUST NOT appear in the browser address bar or in query strings; submission MUST use the request body.

### Key Entities *(include if feature involves data)*

- **User Account**: A registered person who can sign in. Key attributes: unique identifier, full name, email address (unique, case-insensitive), irreversible password hash, role (always USER on self-registration), status (ACTIVE on creation), failed sign-in count (zero on creation), creation timestamp.
- **Security Audit Event**: An append-only record of a security-relevant action. For registration: event type REGISTRATION, outcome SUCCESS, actor (the new account), client IP address, timestamp. Never contains passwords.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A visitor with valid details can complete registration and reach the sign-in screen in under 2 seconds from submission under normal conditions.
- **SC-002**: 100% of registration attempts with a password under 12 characters, a mismatched confirmation, or an invalid email format are refused before any account is created.
- **SC-003**: 100% of attempts to register an email address already in use (in any letter casing) are refused, and 0 duplicate accounts are created.
- **SC-004**: 0 plain-text passwords are found in the account store, application logs, audit log, or API responses during verification testing.
- **SC-005**: 100% of successful registrations produce exactly one audit entry of type REGISTRATION.
- **SC-006**: 100% of self-registrations result in role USER and status ACTIVE, regardless of any values submitted by the client.
- **SC-007**: A first-time visitor can identify and correct every validation problem in a rejected form without contacting support.

## Scope and Exclusions *(explicit)*

### In Scope

- Registration page UI, including inline validation, password guidance, loading state, error banners, and a link to sign-in.
- Server-side validation of all registration inputs.
- Irreversible salted password hashing before storage.
- Creation of a standard USER account with ACTIVE status.
- Recording REGISTRATION events in the security audit log.
- Redirect for already-signed-in visitors.

### Out of Scope (explicitly excluded)

- Email verification links or any confirmation-by-email step.
- Social or third-party login (OAuth or similar).
- Administrator self-signup or any way to create an ADMIN account through registration.
- Password reset or password recovery workflows.
- Recording failed registration attempts in the security audit log (deferred to PRD-019; the audit table needs an acting user, see SEC-005).
- Sign-in, sign-out, session issuance, and lockout behaviour (covered by PRD-002). Registration only redirects to sign-in.
- Profile editing after registration (PRD-003).
- Administrator user management (PRD-004).
- Password complexity rules beyond the 12-character minimum (for example mandatory symbols or uppercase letters), and breached-password checks.
- CAPTCHA, bot detection, and rate limiting of registration attempts (not specified in PRD-001; see Assumptions).
- Terms-of-service or privacy-policy acceptance checkboxes.
- Collection of any data beyond full name, email, and password.
- Wider platform infrastructure beyond the minimal runnable stack: production deployment, HTTPS termination, and the full schema of the other four MVP tables. The minimal Docker Compose stack (frontend, backend, PostgreSQL) required by PRD-001 section 12 is in scope; only the USERS table and the audit log entries required by this feature are created.

## Assumptions

- Email format validation uses a standard, widely accepted email pattern; exact RFC-level conformance is not required.
- Email normalisation is lower-casing plus trimming whitespace. Dots and plus-tags in addresses are not altered.
- The password rules are the 12-character minimum (PRD-001 FR-003 and Business Rules) and the 72-byte maximum (clarified above). No other password rules apply. Passwords are not trimmed, so leading, trailing, and internal spaces are kept as typed.
- Full name is free text (letters, spaces, apostrophes, hyphens, and similar characters are accepted); no character-class restriction is imposed beyond the length limit and non-empty rule.
- The registration confirmation destination is the sign-in screen, as PRD-001 FR-006 specifies for the MVP. The "active session" alternative applies only once PRD-002 is enabled and is not part of this feature.
- If the audit log write fails after the account has been created, the account is kept, the visitor sees a server error, and the failure is reported to operators. Registration is not rolled back to avoid losing a valid account. A visitor who retries the same registration after this failure receives the duplicate-email response (FR-004) with a link to sign in (decided in plan research.md, R5).
- Rate limiting, bot protection, and abuse controls for registration are not defined in PRD-001 and are assumed to be addressed in a later security feature. Flagged as a known gap.
- Initial administrator accounts are not created through this feature (see the constitution's admin seeding rule).
- "Within 2 seconds" in SC-001 refers to the server-side processing and response time under normal load, excluding the visitor's network latency.
- The duplicate-email message states that the email is already registered and is shown on the email field. This is an intentional disclosure that satisfies PRD-001 acceptance criterion 2. It does not offer to sign the user in or reset the password, and it does not reveal any other account details.
- Dependencies: none. This feature establishes the USERS table and the audit log entries that PRD-002 depends on.
