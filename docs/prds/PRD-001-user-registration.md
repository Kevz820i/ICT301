# PRD-001: User Registration

| Field | Value |
| :--- | :--- |
| **Phase & Deliverable** | Phase 1: Secure access for users and administrators |
| **Release** | MVP |
| **Dependencies** | None |
| **Feature Owner** | TBC |
| **Reviewer** | TBC |
| **Status** | Draft for Review |

## 1. Overview
User registration is the entry point to the platform. It enables a new visitor to create a standard user account with verified input rules and a securely protected password. It establishes user account records and security audit records for the platform.

## 2. Objective
Provide a secure, low-friction way for new users to register accounts so that all phishing scans, personal metadata records, and learning resources remain authenticated and isolated per user.

## 3. User Roles
Unauthenticated visitors can access registration and create a standard user account. Signed-in users and administrators are redirected to their main workspace.

## 4. User Stories
1. As a new visitor, I want to create an account using my full name, email address, and a strong password so that I can securely access phishing detection tools.
2. As a system owner, I want passwords stored in a protected form so that credentials remain safe if account records are exposed.

## 5. Functional Requirements

| ID | Requirement |
| :--- | :--- |
| **FR-001** | Provide a registration form collecting full name, email address, password, and password confirmation. |
| **FR-002** | Validate email format, normalise email casing, and reject duplicate email addresses without leaking sensitive details. |
| **FR-003** | Enforce a minimum 12-character password policy and store passwords in a securely protected form. |
| **FR-004** | Assign all newly registered accounts the standard user role and active status by default. |
| **FR-005** | Create account and security audit records as part of registration without recording passwords. |
| **FR-006** | Confirm successful registration and route the user to the sign-in screen (or active session once PRD-002 is enabled). |

## 6. Non-Functional Requirements
Registration completes within 2 seconds. Passwords must never be stored in readable form or written to operational records. Registration details are protected while sent.

## 7. User Interface Requirements
Registration page with clear input checks, password-strength guidance, visible submission progress, clear error messages, and a link to Login.

## 8. Data Requirements
Creates the platform's user account and security audit records. A new account has a unique email address, a protected password, the standard user role, and active status.

## 9. Business Rules
Email addresses must be unique, regardless of letter casing. Self-registration can never assign the administrator role. Passwords must be at least 12 characters.

## 10. Acceptance Criteria
1. Given valid registration details, when submitted, then a new standard account is created with a protected password and an audit record is recorded.
2. Given an email already registered, when submitted, then registration is refused with a clear validation message.
3. Given a password shorter than 12 characters, when submitted, then it is rejected before an account is created.

## 11. Error Handling and Edge Cases
Handle invalid email formats, mismatched password confirmation, duplicate emails, and service interruptions with clear, user-friendly messages.

## 12. In Scope
Registration form, input checks, protected password storage, account records, security audit records, and the minimum running platform.

## 13. Out of Scope
Email verification links, social sign-in, administrator self-signup, and password reset workflows.

## 14. Dependencies
None. Establishes user account and security audit records required by PRD-002 and later features.

## 15. Success Criteria
Checks confirm that valid, duplicate, and invalid registrations behave correctly; a demonstration creates an account with a protected password.

## 16. Problem
Visitors need a safe way to create an account before using private detection and learning features.

## 17. User Journeys
A visitor enters account details, receives clear validation feedback, and proceeds to sign in after successful registration.

## 18. Assumptions
Users provide a unique email address and can access it for account-related communication.

## 19. Telemetry
Record registration success and failure without recording passwords or full form contents.
