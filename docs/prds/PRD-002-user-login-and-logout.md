# PRD-002: User Login and Logout

| Field | Value |
| :--- | :--- |
| **Phase & Deliverable** | Phase 1: Secure access for users and administrators |
| **Release** | MVP |
| **Dependencies** | PRD-001 |
| **Feature Owner** | TBC |
| **Reviewer** | TBC |
| **Status** | Draft for Review |

## 1. Overview
Authentication and session management allow registered Users and Administrators to sign in securely, receive signed JWT session tokens, access role-appropriate routes, and sign out cleanly.

## 2. Objective
Protect all phishing detection, awareness, and administrative features behind verified authentication, brute-force lockouts, and server-side Role-Based Access Control (RBAC).

## 3. User Roles
Unauthenticated Visitor (can sign in). Authenticated User and Administrator (can access permitted routes and sign out).

## 4. User Stories
1. As a registered user, I want to sign in with my email and password so that I can access the phishing analysis workspace.
2. As a security-conscious user, I want my session to expire automatically after inactivity and end immediately when I click Logout.

## 5. Functional Requirements

| ID | Requirement |
| :--- | :--- |
| **FR-001** | Verify submitted email and password against USERS.password_hash and confirm account status is ACTIVE. |
| **FR-002** | Issue a signed JWT upon valid login and update USERS.last_login_at. |
| **FR-003** | Enforce automatic session expiration after 30 minutes of inactivity or 8 hours total duration. |
| **FR-004** | Track failed logins in USERS.failed_login_count; after 5 failed attempts within 15 minutes, set locked_until for 15 minutes. |
| **FR-005** | Enforce server-side JWT and RBAC verification on every protected API endpoint and redirect unauthenticated UI visits to Login. |
| **FR-006** | Provide a Logout action that clears client session state and invalidates or stops accepting the ended session. |
| **FR-007** | Log login success, login failure, lockout, and logout events in SECURITY_AUDIT_LOGS. |

## 6. Non-Functional Requirements
Authentication responds within 1 second. Generic error messages prevent account enumeration. Tokens are signed securely and never exposed in URLs or logs.

## 7. User Interface Requirements
Login page with email and password fields, error alerts for invalid credentials or temporary lockout, and a persistent navigation bar Logout button for signed-in users.

## 8. Data Requirements
Reads USERS (email, password_hash, role, status, failed_login_count, locked_until); updates failed_login_count, locked_until, and last_login_at; appends events to SECURITY_AUDIT_LOGS.

## 9. Business Rules
Deactivated accounts cannot sign in. Locked accounts refuse login until locked_until passes. On MVP login, standard users route to the Phishing Analysis Workspace and Administrators gain access to the Admin Panel.

## 10. Acceptance Criteria
1. Given valid credentials for an ACTIVE account, when submitted, then a signed JWT is issued and the user enters the application.
2. Given 5 consecutive invalid password attempts within 15 minutes, when a 6th attempt occurs, then login is blocked for 15 minutes and logged.
3. Given an unauthenticated request to a protected endpoint, when called, then HTTP 401 is returned.

## 11. Error Handling and Edge Cases
Return uniform invalid-credential errors, clear lockout notices with retry guidance, and handle expired or tampered JWTs by redirecting to Login.

## 12. In Scope
Login form, credential verification, JWT issuance and expiry, brute-force lockout, server-side RBAC middleware, logout, and audit logging.

## 13. Out of Scope
Two-step verification (2FA), password reset emails, and remember-this-device persistent cookies.

## 14. Dependencies
Requires PRD-001 (USERS table and password hashing). Unlocks PRD-003, PRD-004, PRD-005, and all authenticated features.

## 15. Success Criteria
Automated tests verify valid login, lockout enforcement, deactivated account blocking, expired token rejection, and logout behaviour.
