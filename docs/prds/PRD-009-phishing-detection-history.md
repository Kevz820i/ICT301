# PRD-009: Phishing Detection History (Metadata-Only)

Priority: High (MVP, must have)
Build order: 6

| Field | Value |
| :--- | :--- |
| **Phase & Deliverable** | Phase 2: Zero-storage rule-based and AI-powered detection |
| **Release** | MVP |
| **Dependencies** | PRD-005, PRD-008 |
| **Feature Owner** | TBC |
| **Reviewer** | TBC |
| **Status** | Draft for Review |

## 1. Overview
This feature provides signed-in users with a private, filterable history of their past phishing checks. Consistent with the zero-storage approach, history shows dates, input types, risk levels, warning signs, and whether rules or AI produced the result without retaining original emails or links.

## 2. Objective
Give users visibility into their past threat patterns while preserving strict data minimisation and eliminating exposure of private communications.

## 3. User Roles
Authenticated User and Administrator (can view and filter only their own scan metadata). Visitor has no access.

## 4. User Stories
1. As a signed-in user, I want to review my past scan dates, input types, risk levels, and triggered warning signs so that I can recognise recurring scam patterns.
2. As a privacy-focused user, I want confirmation that my history stores only scan metadata and never my raw emails or URLs.

## 5. Functional Requirements

| ID | Requirement |
| :--- | :--- |
| **FR-001** | List the signed-in user's scan records newest first, 20 per page. |
| **FR-002** | Display scan date, input type (email, link, domain, sender), risk level, result source (rules or AI), and warning signs. |
| **FR-003** | Provide combinable filters for input type, risk level, and date range, with one-click reset. |
| **FR-004** | Allow opening a scan to inspect its warning signs and, when available, a related learning lesson from PRD-010. |
| **FR-005** | Ensure users can view only their own scan history and do not reveal whether another user's scan exists. |
| **FR-006** | Display a clear empty state for new users and a brief banner explaining that raw emails and URLs are not stored for privacy. |

## 6. Non-Functional Requirements
History pages load within 2 seconds for up to 1,000 scan records. Each user can see only their own history.

## 7. User Interface Requirements
My History page with filters, risk and result-source labels (rules or AI), selectable scan details, a privacy notice, and a helpful empty state.

## 8. Data Requirements
Reads only non-sensitive scan details belonging to the signed-in user. Never reads or exposes original email or link content.

## 9. Business Rules
Users can only view their own scan records. Administrators viewing My History see only their own scans; optional aggregate views are described in PRD-015.

## 10. Acceptance Criteria
1. Given a user with past email and link scans, when filtering by high risk and the last 30 days, then only matching personal scan records appear.
2. Given a user requesting another user's scan, when received, then access is refused without revealing whether the record exists.
3. Given a new user with zero scans, when opening My History, then the helpful empty state is shown.

## 11. Error Handling and Edge Cases
Handle invalid date ranges, out-of-bounds pages, and scans the user does not own clearly.

## 12. In Scope
Paginated scan history, filters, warning-sign details, ownership checks, and empty state.

## 13. Out of Scope
Storing or displaying raw email text/URLs, deleting history (PRD-020), charts (PRD-014), and CSV export (PRD-018).

## 14. Dependencies
Requires only PRD-005 and PRD-008 for scan history. When available, AI details from PRD-007 may also appear. Feeds PRD-014, PRD-015, PRD-016, and PRD-020.

## 15. Success Criteria
Checks verify pagination, combined filters, strict user separation, and absence of original user content.

## 16. Problem
Users need to revisit prior scan outcomes and recognise recurring scam patterns without storing private messages.

## 17. User Journeys
A signed-in user filters past scans, opens a result to review warning signs, and follows an available lesson link.

## 18. Assumptions
PRD-005 and PRD-008 provide the scan results. AI detail is shown when available but is not required for history.

## 19. Telemetry
Record history visits and selected filters without collecting scan content or exposing another user's records.
