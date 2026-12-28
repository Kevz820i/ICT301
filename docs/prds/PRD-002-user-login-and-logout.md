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
Login allows registered users and administrators to sign in securely, use only the features allowed for their current account, and sign out cleanly.

## 2. Objective
Protect platform features with verified sign-in, temporary lockouts, and an administrator role check on every request. Establish the first administrator securely without public self-registration.

## 3. User Roles
Unauthenticated Visitor (can sign in). Authenticated User and Administrator (can access permitted routes and sign out).

## 4. User Stories
1. As a registered user, I want to sign in with my email and password so that I can access the phishing analysis workspace.
2. As a security-conscious user, I want to be asked to sign in again after inactivity and to be signed out immediately when I click Logout.

## 5. Functional Requirements

| ID | Requirement |
| :--- | :--- |
| **FR-001** | Verify the submitted email and password and confirm the account is active. |
| **FR-002** | Sign the user in after a valid login and record the user's most recent sign-in time. |
| **FR-003** | Require the user to sign in again after 30 minutes of inactivity or 8 hours total duration. |
| **FR-004** | Track failed logins; after 5 failed attempts within 15 minutes, temporarily lock the account for 15 minutes. |
| **FR-005** | Check sign-in and the account's current role on every request, and send unauthenticated visitors to Login. |
| **FR-006** | Provide a Logout action that signs the user out immediately and prevents further use of the ended sign-in. |
| **FR-007** | Log successful and failed sign-ins, lockouts, and sign-outs in the security audit history. |
| **FR-008** | Establish the first administrator through a secure, non-public setup process. |

## 6. Non-Functional Requirements
Sign-in responds within 1 second. Generic error messages prevent account discovery. Credentials and verification details are never displayed or recorded in audit history.

## 7. User Interface Requirements
Login page with email and password fields, error alerts for invalid credentials or temporary lockout, and a persistent navigation bar Logout button for signed-in users.

## 8. Data Requirements
Uses account email, protected password, role, account status, failed-attempt count, lockout expiry, and last sign-in time. PRD-002 adds the last sign-in and lockout-expiry details to the account records established by PRD-001, and appends sign-in events to the security audit history.

## 9. Business Rules
Every request re-checks that the account is active and uses its current role. A deactivated or demoted user loses access immediately. Locked accounts cannot sign in until the lockout expires. Standard users enter the Phishing Analysis Workspace; administrators can use administrator features.

## 10. Acceptance Criteria
1. Given valid credentials for an active account, when submitted, then the user is signed in and enters the application.
2. Given 5 consecutive invalid password attempts within 15 minutes, when a 6th attempt occurs, then login is blocked for 15 minutes and logged.
3. Given a request without an active sign-in, when it reaches a protected feature, then access is refused and the visitor is prompted to sign in.
4. Given an account is deactivated or its role is changed, when that user makes the next request, then access reflects the new account status and role.
5. Given an administrator account is first established, when setup completes, then public visitors cannot assign themselves administrator access.

## 11. Error Handling and Edge Cases
Return uniform invalid-credential messages, clear lockout notices with retry guidance, and send signed-out users back to Login.

## 12. In Scope
Login form, credential checks, sign-in expiry, temporary lockouts, current-role checks on every request, first-administrator setup, logout, and audit history.

## 13. Out of Scope
Two-step verification (2FA; see PRD-021) and password reset emails.

## 14. Dependencies
Requires PRD-001 (account records, protected password storage, and security audit history). Unlocks PRD-003, PRD-004, PRD-005, PRD-021, and all authenticated features.

## 15. Success Criteria
Checks verify valid login, lockout enforcement, immediate deactivation and role-change enforcement, expired session rejection, and sign-out behaviour.

## 16. Problem
Users and administrators need protected access, while account changes must take effect without delay.

## 17. User Journeys
A user signs in and signs out; an administrator is established through private setup; each later request reflects the account's current status and role.

## 18. Assumptions
PRD-001 establishes the account and audit records. PRD-021 adds the required two-step sign-in rules.

## 19. Telemetry
Record sign-in outcomes, lockouts, sign-outs, account-status refusals, and role-check outcomes without recording passwords or verification details.
