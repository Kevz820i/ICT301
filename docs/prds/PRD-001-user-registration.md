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
User registration is the entry point to the platform. It enables a new visitor to create a standard user account with verified input rules and irreversibly hashed credentials, while establishing the minimum runnable end-to-end Dockerised web application and PostgreSQL stack.

## 2. Objective
Provide a secure, low-friction way for new users to register accounts so that all phishing scans, personal metadata records, and learning resources remain authenticated and isolated per user.

## 3. User Roles
Unauthenticated Visitor (can access registration and create a standard USER account). Already signed-in Users and Administrators are redirected to their main workspace.

## 4. User Stories
1. As a new visitor, I want to create an account using my full name, email address, and a strong password so that I can securely access phishing detection tools.
2. As a system owner, I want passwords hashed irreversibly before storage so that credentials remain protected even if the database is compromised.

## 5. Functional Requirements

| ID | Requirement |
| :--- | :--- |
| **FR-001** | Provide a registration form collecting full name, email address, password, and password confirmation. |
| **FR-002** | Validate email format, normalise email casing, and reject duplicate email addresses without leaking sensitive details. |
| **FR-003** | Enforce a minimum 12-character password policy and hash the password using salted bcrypt before persistence. |
| **FR-004** | Assign all newly registered accounts the standard USER role and ACTIVE status by default. |
| **FR-005** | Record the registration event in SECURITY_AUDIT_LOGS without logging plain-text passwords. |
| **FR-006** | Confirm successful registration and route the user to the sign-in screen (or active session once PRD-002 is enabled). |

## 6. Non-Functional Requirements
Registration completes within 2 seconds. Passwords must never be stored in plain text or written to application logs. All form traffic uses HTTPS outside local development.

## 7. User Interface Requirements
Clean registration page with inline field validation, password strength guidance, loading spinner during submission, clear error banners, and a link to the login page.

## 8. Data Requirements
Writes a new record to USERS (user_id, full_name, email [UNIQUE], password_hash, role='USER', status='ACTIVE', failed_login_count=0, created_at) and appends a REGISTRATION event to SECURITY_AUDIT_LOGS.

## 9. Business Rules
Email addresses must be unique (case-insensitive). Self-registration can never assign the ADMIN role. Passwords must be at least 12 characters.

## 10. Acceptance Criteria
1. Given valid registration details, when submitted, then a USER record is created in USERS with a hashed password and an audit log entry is recorded.
2. Given an email already registered, when submitted, then registration is refused with a clear validation message.
3. Given a password shorter than 12 characters, when submitted, then validation rejects it before account creation.

## 11. Error Handling and Edge Cases
Handle invalid email formats, mismatched password confirmation, duplicate emails, and database connection errors gracefully with user-friendly messages and HTTP 4xx/5xx codes.

## 12. In Scope
Registration UI, backend validation, bcrypt password hashing, USERS table creation, audit log recording, and minimum Docker Compose setup.

## 13. Out of Scope
Email verification links, social login (OAuth), administrator self-signup, and password reset workflows.

## 14. Dependencies
None. Establishes the baseline repository and USERS table required by PRD-002 and all subsequent features.

## 15. Success Criteria
Automated unit and integration tests pass for valid, duplicate, and invalid registrations; end-to-end demo creates a hashed user record in PostgreSQL.
