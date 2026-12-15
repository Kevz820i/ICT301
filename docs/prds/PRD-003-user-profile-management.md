# PRD-003: User Profile Management

| Field | Value |
| :--- | :--- |
| **Phase & Deliverable** | Phase 1: Secure access for users and administrators |
| **Release** | Later |
| **Dependencies** | PRD-002 |
| **Feature Owner** | TBC |
| **Reviewer** | TBC |
| **Status** | Draft for Review |

## 1. Overview
User profile management allows signed-in Users and Administrators to view and update their own personal details and rotate their password without administrator assistance.

## 2. Objective
Empower users to keep their account information accurate and maintain strong password hygiene while enforcing strict account ownership.

## 3. User Roles
Authenticated User and Administrator (can view and edit only their own profile). Visitor has no access.

## 4. User Stories
1. As a signed-in user, I want to update my full name or email address so that my account stays current.
2. As a signed-in user, I want to change my password by confirming my current password so that my account stays secure.

## 5. Functional Requirements

| ID | Requirement |
| :--- | :--- |
| **FR-001** | Display the authenticated user's full name, email address, role (read-only), and account creation date. |
| **FR-002** | Allow updating full name and email address with uniqueness and format validation. |
| **FR-003** | Allow changing password after verifying the current password and enforcing the 12-character minimum policy. |
| **FR-004** | Enforce strict server-side ownership so users can only view or modify their own USERS record. |
| **FR-005** | Log email and password changes in SECURITY_AUDIT_LOGS without recording password values. |

## 6. Non-Functional Requirements
Profile updates complete within 2 seconds. Password changes immediately re-hash using bcrypt and never leak credentials in responses or logs.

## 7. User Interface Requirements
My Profile page with separate sections for personal details and password update, inline validation, confirmation toast messages, and error states.

## 8. Data Requirements
Reads and updates USERS (full_name, email, password_hash) strictly for the authenticated user_id; appends audit records to SECURITY_AUDIT_LOGS.

## 9. Business Rules
Users cannot change their own role or account status. Email updates cannot collide with an existing user's email.

## 10. Acceptance Criteria
1. Given a signed-in user updating their full name, when saved, then USERS updates and the new name displays immediately.
2. Given an incorrect current password during a password change, when submitted, then the change is rejected.
3. Given a request attempting to edit another user_id, when called, then access is denied.

## 11. Error Handling and Edge Cases
Handle duplicate email conflicts, invalid current password, weak new passwords, and expired sessions cleanly.

## 12. In Scope
Profile view, name/email edit, password change, ownership checks, and audit logging.

## 13. Out of Scope
Profile avatars, role management (PRD-004), account deletion (PRD-020), and notification preferences.

## 14. Dependencies
Requires PRD-002 (authenticated sessions and ownership verification).

## 15. Success Criteria
Automated tests confirm valid updates, duplicate email rejection, wrong current password rejection, and strict ownership isolation.
