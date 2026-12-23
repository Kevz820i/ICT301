# PRD-004: Administrator User Management

| Field | Value |
| :--- | :--- |
| **Phase & Deliverable** | Phase 1: Secure access for users and administrators |
| **Release** | MVP |
| **Dependencies** | PRD-002 |
| **Feature Owner** | TBC |
| **Reviewer** | TBC |
| **Status** | Draft for Review |

## 1. Overview
Administrator user management provides role-restricted controls to search accounts, activate or deactivate users, promote or demote roles, and securely bootstrap the initial Administrator account.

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
| **FR-002** | Display account metadata (full_name, email, role, status, created_at, last_login_at) without exposing password hashes. |
| **FR-003** | Allow Administrators to deactivate or reactivate accounts with confirmation and a mandatory reason. |
| **FR-004** | Allow Administrators to change a user's role between USER and ADMIN after confirmation. |
| **FR-005** | Prevent Administrators from deactivating themselves, demoting themselves, or removing the last active Administrator. |
| **FR-006** | Provide a secure, non-public bootstrap mechanism to seed the first Administrator during deployment. |
| **FR-007** | Log every admin action and refused non-admin access attempt in SECURITY_AUDIT_LOGS. |

## 6. Non-Functional Requirements
Directory searches return within 2 seconds. Every administrative endpoint enforces server-side ADMIN role verification.

## 7. User Interface Requirements
Admin User Management page featuring search bar, role/status filters, paginated table, confirmation modals requiring a reason for status/role changes, and clear feedback banners.

## 8. Data Requirements
Reads and updates USERS (role, status); appends actor_id, target_user_id, event_type, outcome, and reason to SECURITY_AUDIT_LOGS.

## 9. Business Rules
At least one ACTIVE Administrator must always remain. Deactivating a user blocks future logins immediately.

## 10. Acceptance Criteria
1. Given an Administrator deactivating a user with a reason, when confirmed, then USERS.status becomes DEACTIVATED and an audit log is recorded.
2. Given the last active Administrator attempting to demote themselves, when submitted, then the request is refused.
3. Given a standard USER calling an admin endpoint, when called, then HTTP 403 is returned and logged.

## 11. Error Handling and Edge Cases
Handle non-existent user IDs, missing confirmation reasons, self-lockout attempts, and unauthorised role access.

## 12. In Scope
Admin user directory, search/filter, activate/deactivate, role management, secure initial admin seeding, and audit logging.

## 13. Out of Scope
Editing users' names/passwords, permanent account deletion (PRD-020), and bulk CSV user imports.

## 14. Dependencies
Requires PRD-002. Unlocks PRD-006, PRD-010, PRD-015, PRD-017, and PRD-019.

## 15. Success Criteria
Automated tests validate RBAC enforcement, last-admin protection, status updates, and audit log generation.
