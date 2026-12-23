# PRD-009: Phishing Detection History (Metadata-Only)

| Field | Value |
| :--- | :--- |
| **Phase & Deliverable** | Phase 2: Zero-storage rule-based and AI-powered detection |
| **Release** | MVP |
| **Dependencies** | PRD-007, PRD-008 |
| **Feature Owner** | TBC |
| **Reviewer** | TBC |
| **Status** | Draft for Review |

## 1. Overview
This feature provides signed-in users with a private, filterable history of their past phishing scans using the metadata stored in SCAN_METADATA. Consistent with the zero-storage security architecture, history shows timestamps, input types, risk levels, triggered indicators, and routing method without retaining raw emails or URLs.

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
| **FR-001** | List the signed-in user's SCAN_METADATA records newest first, paginated at 20 rows per page. |
| **FR-002** | Display scanned_at timestamp, input_type (EMAIL, URL, DOMAIN, SENDER), risk_level, resolved_by (PREFILTER, AI, PARTIAL), and triggered_indicators. |
| **FR-003** | Provide combinable filters for input_type, risk_level, and date range, with one-click reset. |
| **FR-004** | Allow opening a row to inspect the full list of triggered indicator categories and linked learning lessons (once PRD-010 exists). |
| **FR-005** | Enforce strict server-side ownership so requests for another user's scan_id return HTTP 404/403 without disclosing existence. |
| **FR-006** | Display a clear empty state for new users and a brief banner explaining that raw emails and URLs are not stored for privacy. |

## 6. Non-Functional Requirements
History pages load within 2 seconds for up to 1,000 metadata records. Strict tenant isolation per user_id.

## 7. User Interface Requirements
My History table with filter controls, risk colour badges, resolution badges (Pre-Filter vs. AI), detail drawer/modal, privacy notice banner, and empty state with scan shortcut buttons.

## 8. Data Requirements
Reads strictly from SCAN_METADATA filtered by the authenticated user_id. Never reads or exposes raw email bodies or URL strings.

## 9. Business Rules
Users can only view their own scan records. Administrators viewing My History see only their own personal scans (aggregate views live in PRD-015).

## 10. Acceptance Criteria
1. Given a user with past email and URL scans, when filtering by HIGH risk and last 30 days, then only matching personal metadata records appear.
2. Given a user requesting another user's scan_id, when called, then access is refused without revealing whether the record exists.
3. Given a new user with zero scans, when opening My History, then the helpful empty state is shown.

## 11. Error Handling and Edge Cases
Handle invalid date ranges, out-of-bounds pagination, and unauthorised scan IDs cleanly.

## 12. In Scope
Paginated metadata history list, multi-criteria filters, indicator detail view, ownership enforcement, and empty state.

## 13. Out of Scope
Storing or displaying raw email text/URLs, deleting history (PRD-020), charts (PRD-014), and CSV export (PRD-018).

## 14. Dependencies
Requires PRD-007 and PRD-008 (populating SCAN_METADATA). Feeds PRD-014, PRD-015, PRD-016, and PRD-020.

## 15. Success Criteria
Automated tests verify pagination, combined filters, strict cross-user isolation, and absence of raw user input.
