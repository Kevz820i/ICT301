# PRD-014: Personal Cybersecurity Dashboard

| Field | Value |
| :--- | :--- |
| **Phase & Deliverable** | Phase 4: User and admin visibility of activity and feedback |
| **Release** | Later |
| **Dependencies** | PRD-009 |
| **Feature Owner** | TBC |
| **Reviewer** | TBC |
| **Status** | Draft for Review |

## 1. Overview
The Personal Cybersecurity Dashboard summarises a signed-in user's own scan metadata from SCAN_METADATA, displaying total scans, High-risk counts, a 3-month risk trend chart, recent metadata records, and a rule-based suggested next step.

## 2. Objective
Give each user an at-a-glance overview of their phishing exposure trends and actionable next steps to strengthen personal security.

## 3. User Roles
Authenticated User and Administrator (can view strictly their own personal metrics). Visitor has no access.

## 4. User Stories
1. As a signed-in user, I want to see my total scans, High-risk counts, and 3-month risk trend so that I understand my exposure over time.
2. As a new user, I want a welcoming empty state with quick-start buttons so I know where to begin.

## 5. Functional Requirements

| ID | Requirement |
| :--- | :--- |
| **FR-001** | Display personal summary tiles derived from SCAN_METADATA: total scans, High-risk scans, and scans in the current month. |
| **FR-002** | Render a 3-month chart showing the user's scan counts grouped by risk_level (LOW, MEDIUM, HIGH) with an accessible data table equivalent. |
| **FR-003** | List the 5 most recent metadata scans with input type, timestamp, risk level, and link to detail view (PRD-009). |
| **FR-004** | Display a deterministic, rule-based 'Suggested next step' card (e.g., linking to a relevant Learning Centre lesson based on recent High-risk indicators). |
| **FR-005** | Show optional training metric tiles only if and when PRD-011 or PRD-012 are implemented. |
| **FR-006** | Isolate all queries strictly to the authenticated user_id and display a friendly empty state for new users. |

## 6. Non-Functional Requirements
Dashboard loads within 2 seconds. Charts include screen-reader accessible labels and tabular fallbacks. Zero cross-user data leakage.

## 7. User Interface Requirements
Personal Dashboard layout with KPI cards, 3-month stacked bar/line chart, recent scans list, suggested next step banner, and new-user onboarding empty state.

## 8. Data Requirements
Executes read-only aggregation queries against SCAN_METADATA filtered by the authenticated user_id.

## 9. Business Rules
Suggestions are strictly rule-based (not AI-generated) to remain predictable and zero-cost.

## 10. Acceptance Criteria
1. Given a user with recorded scans, when opening the dashboard, then all tile totals and chart values match their SCAN_METADATA rows.
2. Given a new user with no scans, when opening the dashboard, then the onboarding empty state appears.
3. Given two users, when each views the dashboard, then neither can access the other's metrics.

## 11. Error Handling and Edge Cases
Handle zero-data months in charts cleanly and fall back gracefully if an aggregation query fails.

## 12. In Scope
KPI tiles, 3-month risk trend chart, 5 recent metadata scans, rule-based suggestion card, and empty state.

## 13. Out of Scope
Peer leaderboards, CSV export, raw email previews, and platform-wide admin metrics (PRD-015).

## 14. Dependencies
Requires PRD-009 (SCAN_METADATA records). Optional training tiles depend on PRD-011/012.

## 15. Success Criteria
Automated tests verify aggregation accuracy, cross-user isolation, and empty-state rendering.
