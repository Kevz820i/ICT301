# PRD-019: Security Audit Logs

| Field | Value |
| :--- | :--- |
| **Phase & Deliverable** | Phase 6: Security, auditing, and privacy |
| **Release** | Later |
| **Dependencies** | PRD-004 |
| **Feature Owner** | TBC |
| **Reviewer** | TBC |
| **Status** | Draft for Review |

## 1. Overview
Security event recording begins in PRD-001 using the append-only SECURITY_AUDIT_LOGS table. This PRD delivers the Administrator-facing read-only interface to search, filter, and inspect security and administrative events for incident investigation and governance.

## 2. Objective
Give Administrators transparent, tamper-resistant visibility into authentication anomalies, role changes, library updates, and refused access attempts.

## 3. User Roles
Administrator (read-only search and inspection of audit logs). Standard User and Visitor (strictly refused).

## 4. User Stories
1. As an administrator, I want to filter audit logs by event type, outcome, and date range so I can investigate repeated login lockouts or unexpected role changes.
2. As a security reviewer, I want assurance that audit logs are append-only and never contain passwords or user scan inputs.

## 5. Functional Requirements

| ID | Requirement |
| :--- | :--- |
| **FR-001** | Provide Administrators with a paginated read-only log viewer (50 rows per page, newest first) filterable by date range, event_type, outcome (SUCCESS/FAILURE), and actor/target user. |
| **FR-002** | Display events recorded across the platform: registration, login success/failure, lockouts, logout, profile/password changes, account activation/deactivation, role changes, knowledge library updates, report exports, refused admin access, and data/account deletions. |
| **FR-003** | Show log_id, created_at, event_type, actor_id, target_user_id, outcome, reason, and ip_address in the detail view. |
| **FR-004** | Enforce append-only integrity: provide zero UI or API endpoints to edit or delete individual log rows. |
| **FR-005** | Guarantee passwords, JWTs, and submitted email/URL content are never written to SECURITY_AUDIT_LOGS. |
| **FR-006** | Enforce automated 12-month retention cleanup for aged audit logs and refuse all non-admin access. |

## 6. Non-Functional Requirements
Log queries return within 2 seconds; append-only immutability at the application layer; strict exclusion of secrets and PII payloads.

## 7. User Interface Requirements
Admin Audit Logs page with multi-filter bar, paginated table, outcome status badges, and slide-over event detail inspector.

## 8. Data Requirements
Reads SECURITY_AUDIT_LOGS (log_id, actor_id, target_user_id, event_type, outcome, reason, ip_address, created_at) joined with USERS for display labels.

## 9. Business Rules
Logs cannot be edited or manually deleted via the web app. When a user deletes their account (PRD-020), historical audit rows remain with personal identifiers anonymised.

## 10. Acceptance Criteria
1. Given recorded login failures and role changes, when an Administrator filters by event_type='ROLE_CHANGE', then only matching entries appear newest-first.
2. Given any audit log record inspected, then no password hash, token, or raw scan content appears.
3. Given a standard USER calling the audit log endpoint, then HTTP 403 is returned.

## 11. Error Handling and Edge Cases
Handle invalid filter parameters, empty search results, and unauthorised access cleanly.

## 12. In Scope
Admin read-only audit log viewer, multi-criteria filtering, detail inspector, immutability enforcement, and 12-month retention.

## 13. Out of Scope
Real-time SIEM alerting, logging routine read-only page views, and manual log editing.

## 14. Dependencies
Requires PRD-004 (Administrator role). Populated incrementally from PRD-001 onward.

## 15. Success Criteria
Automated tests verify filtering, absence of edit/delete endpoints, secret exclusion, and strict admin RBAC.
