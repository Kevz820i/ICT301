# PRD-019: Security Audit Logs

Priority: High (MVP, must have)
Build order: 13

| Field | Value |
| :--- | :--- |
| **Phase & Deliverable** | Phase 6: Security, auditing, and privacy |
| **Release** | MVP |
| **Dependencies** | PRD-002 |
| **Feature Owner** | TBC |
| **Reviewer** | TBC |
| **Status** | Draft for Review |

## 1. Overview
Security event recording begins in PRD-001. This PRD delivers the administrator-facing read-only view to search, filter, and inspect security and administrative events for incident investigation and governance.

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
| **FR-001** | Provide Administrators with a paginated, read-only log view (50 rows per page, newest first) filterable by date range, event type, outcome, and actor or affected user. |
| **FR-002** | Display registration, sign-in, lockout, sign-out, profile/password changes, account and role changes, knowledge library updates, report exports, refused administrator access, and data/account deletions. |
| **FR-003** | Show event date, event type, actor, affected user, outcome, reason, and IP address in the detail view. |
| **FR-004** | Keep audit records append-only; do not allow individual records to be changed or deleted through the platform. |
| **FR-005** | Never record passwords, session details, or submitted email/link content. |
| **FR-006** | Follow the single 12-month privacy retention process described in PRD-020, and refuse all non-administrator access. |

## 6. Non-Functional Requirements
Log searches return within 2 seconds. Records cannot be changed through the platform and must exclude secrets and submitted content.

## 7. User Interface Requirements
Admin Audit Logs page with filters, a paginated event list, and a selectable event-detail view.

## 8. Data Requirements
Shows event date, type, actor, affected user, outcome, reason, and IP address with readable account labels.

## 9. Business Rules
Logs cannot be edited or manually deleted through the platform. When a user deletes their account (PRD-020), historical audit records remain with personal identifiers anonymised. Refer to PRD-020 for retention and IP anonymisation.

## 10. Acceptance Criteria
1. Given recorded login failures and role changes, when an Administrator filters by event type, then only matching entries appear newest-first.
2. Given any audit record inspected, then no password, session detail, or raw scan content appears.
3. Given a standard user requesting the audit log view, then access is refused.

## 11. Error Handling and Edge Cases
Handle invalid filters, empty search results, and unauthorised access clearly.

## 12. In Scope
Administrator read-only audit log view, filters, detail view, immutable records, and the retention policy described in PRD-020.

## 13. Out of Scope
Real-time security alerts, recording routine page views, and manual log editing.

## 14. Dependencies
Requires PRD-002 (administrator access). Audit records are populated incrementally from PRD-001 onward.

## 15. Success Criteria
Checks verify filtering, record immutability, secret exclusion, and administrator-only access.

## 16. Problem
Administrators need a trustworthy record of important account and platform events.

## 17. User Journeys
An administrator filters events, inspects a record, and investigates an access or account change.

## 18. Assumptions
PRD-001 begins audit recording. PRD-020 owns the single retention and IP anonymisation process.

## 19. Telemetry
Record audit-view searches without recording the searcher's private account details or scan content.
