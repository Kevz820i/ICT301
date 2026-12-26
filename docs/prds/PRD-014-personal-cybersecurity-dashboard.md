# PRD-014: Personal Cybersecurity Dashboard

Priority: High (MVP, must have)
Build order: 10

| Field | Value |
| :--- | :--- |
| **Phase & Deliverable** | Phase 4: User and admin visibility of activity and feedback |
| **Release** | MVP |
| **Dependencies** | PRD-009; optional links use PRD-010 for lessons and PRD-011 and PRD-012 for training metrics |
| **Feature Owner** | TBC |
| **Reviewer** | TBC |
| **Status** | Draft for Review |

## 1. Overview
The Personal Cybersecurity Dashboard summarises a signed-in user's own scan history, displaying total scans, High-risk counts, a 3-month risk trend, recent scan results, and an optional rule-based suggested next step.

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
| **FR-001** | Display personal summary tiles: total scans, High-risk scans, and scans in the current month. |
| **FR-002** | Show a 3-month chart of scan counts grouped by risk level (low, medium, high), with an accessible text alternative. |
| **FR-003** | List the 5 most recent scans with input type, date, risk level, and a link to scan details (PRD-009). |
| **FR-004** | When PRD-010 is available, display a rule-based 'Suggested next step' card linking to a relevant lesson. |
| **FR-005** | Show training metric tiles when the corresponding PRD-011 or PRD-012 data is available. |
| **FR-006** | Show only the signed-in user's data and display a friendly empty state for new users. |

## 6. Non-Functional Requirements
Dashboard loads within 2 seconds. Charts include screen-reader accessible labels and tabular fallbacks. Zero cross-user data leakage.

## 7. User Interface Requirements
Personal Dashboard layout with KPI cards, 3-month stacked bar/line chart, recent scans list, suggested next step banner, and new-user onboarding empty state.

## 8. Data Requirements
Uses only the signed-in user's scan history to calculate dashboard totals.

## 9. Business Rules
Suggestions are strictly rule-based (not AI-generated) to remain predictable and zero-cost.

## 10. Acceptance Criteria
1. Given a user with recorded scans, when opening the dashboard, then all tile totals and chart values match their scan history.
2. Given a new user with no scans, when opening the dashboard, then the onboarding empty state appears.
3. Given two users, when each views the dashboard, then neither can access the other's metrics.

## 11. Error Handling and Edge Cases
Handle months with no scans clearly and explain when dashboard totals cannot be calculated.

## 12. In Scope
Summary tiles, 3-month risk trend chart, 5 recent scans, optional lesson suggestion, and empty state.

## 13. Out of Scope
Peer leaderboards, CSV export, raw email previews, and platform-wide admin metrics (PRD-015).

## 14. Dependencies
Requires PRD-009 (scan history). PRD-010 is an optional link for lesson suggestions. PRD-011 and PRD-012 are optional links for their respective training metrics.

## 15. Success Criteria
Checks verify aggregation accuracy, cross-user isolation, and empty-state rendering.

## 16. Problem
Users need a quick, private overview of their own scan patterns and possible next steps.

## 17. User Journeys
A user reviews scan trends, opens a recent result, and follows an optional lesson or training link.

## 18. Assumptions
PRD-009 provides the required scan history. Lesson and training suggestions appear only when their related features are available.

## 19. Telemetry
Record dashboard visits and selected links without combining or exposing different users' histories.
