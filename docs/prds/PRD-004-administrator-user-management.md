# PRD-004: Administrator User Management

Priority: Nice to have (optional)
Build order: 15

| Field | Value |
| :--- | :--- |
| **Phase & Deliverable** | Phase 1: Secure access for users and administrators |
| **Release** | Later |
| **Dependencies** | PRD-002 |
| **Feature Owner** | TBC |
| **Reviewer** | TBC |
| **Status** | Draft for Review |

## 1. Overview
Administrator user management provides role-restricted controls to search accounts, activate or deactivate users, and promote or demote roles.

## 2. Objective
Give Administrators operational control over user access and platform governance without shipping insecure default credentials.

## 3. User Roles
Administrator (full access to user directory and account controls). Standard User and Visitor (strictly refused).

## 4. User Stories
1. As an administrator, I want to search users and deactivate an abusive account so that platform resources are protected.
2. As an administrator, I want to promote a team member to Administrator so that they can manage the knowledge base and lessons.

## 5. Functional Requirements

| ID | Requirement |
| :--- | :--- |
| **FR-001** | Provide a paginated user directory (20 per page) searchable by name or email and filterable by role and status. |
| **FR-002** | Display account details including name, email, role, status, account creation date, and last sign-in date without exposing protected passwords. |
| **FR-003** | Allow Administrators to deactivate or reactivate accounts with confirmation and a mandatory reason. |
| **FR-004** | Allow Administrators to change a user's role between standard user and administrator after confirmation. |
| **FR-005** | Prevent Administrators from deactivating themselves, demoting themselves, or removing the last active Administrator. |
| **FR-006** | Log every administrator action and refused non-administrator access attempt in the security audit history. |

## 6. Non-Functional Requirements
Directory searches return within 2 seconds.

## 7. User Interface Requirements
Administrator account page with search, role and status filters, a paginated account list, confirmation before status or role changes, and clear feedback.

## 8. Data Requirements
Uses account roles and statuses; records the administrator, affected account, event, outcome, and reason in the security audit history.

## 9. Business Rules
At least one active Administrator must always remain. Deactivating a user blocks future sign-ins immediately.

## 10. Acceptance Criteria
1. Given an Administrator deactivating a user with a reason, when confirmed, then the account is marked inactive and an audit record is created.
2. Given the last active Administrator attempting to demote themselves, when submitted, then the request is refused.
3. Given a standard user requesting an administrator feature, when access is checked, then access is refused and recorded.

## 11. Error Handling and Edge Cases
Handle non-existent user IDs, missing confirmation reasons, self-lockout attempts, and unauthorised role access.

## 12. In Scope
Administrator account directory, search/filter, activate/deactivate, role management, and audit logging. Secure setup of the first administrator is covered by PRD-002.

## 13. Out of Scope
Editing users' names/passwords, permanent account deletion (PRD-020), and bulk CSV user imports.

## 14. Dependencies
Requires PRD-002.

## 15. Success Criteria
Checks validate administrator-only access, last-administrator protection, status updates, and audit records.

## 16. Problem
Administrators need optional account-management tools to maintain access and platform governance.

## 17. User Journeys
An administrator finds an account, reviews its status, and confirms a role or access change with a reason.

## 18. Assumptions
The first administrator is established securely through PRD-002; this optional feature manages later account changes.

## 19. Telemetry
Record account changes and refused administrator access without recording passwords.
