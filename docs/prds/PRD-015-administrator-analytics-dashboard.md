# PRD-015: Administrator Analytics Dashboard

Priority: Nice to have (optional)
Build order: 17

| Field | Value |
| :--- | :--- |
| **Phase & Deliverable** | Phase 4: User and admin visibility of activity and feedback |
| **Release** | Later |
| **Dependencies** | PRD-002, PRD-009 |
| **Feature Owner** | TBC |
| **Reviewer** | TBC |
| **Status** | Draft for Review |

## 1. Overview
The Administrator Analytics Dashboard provides platform-wide, strictly aggregated insights across selectable date ranges, highlighting threat distributions, top warning signs, rule-based resolution rates, and AI availability without exposing individual user data.

## 2. Objective
Give Administrators visibility into phishing trends, how often rule-based checks resolve cases before AI review, and AI availability while upholding zero-storage privacy.

## 3. User Roles
Administrator (full access to aggregated analytics). Standard User and Visitor (strictly refused).

## 4. User Stories
1. As an administrator, I want to monitor total scans, top warning signs, and risk distributions across selectable date ranges so I can prioritise new lessons.
2. As an administrator, I want to track the rule-based resolution rate and AI availability so I can understand detection efficiency and service reliability.

## 5. Functional Requirements

| ID | Requirement |
| :--- | :--- |
| **FR-001** | Restrict access strictly to Administrators; refuse and record non-administrator requests in the security audit history. |
| **FR-002** | Provide date range selection (7 days, 30 days, 90 days, and custom range) updating all metrics accurately. |
| **FR-003** | Display aggregated detection tiles: total scans by input type, High-risk share, rule-based resolution rate, and AI unavailable rate. |
| **FR-004** | Display charts for daily scan volume by risk level and top warning signs across the selected range. |
| **FR-005** | Show strictly aggregated totals and percentages; never expose user names, emails, or raw submissions. |
| **FR-006** | Use a configurable minimum group size when displaying breakdowns by risk level, input type, or warning sign. Default to 5 distinct users; allow a setting of 1 for demonstrations. Suppress smaller groups. |
| **FR-007** | Include a concise plain-language description and accessible data table for every chart. |

## 6. Non-Functional Requirements
Loads within 3 seconds for 90 days of metadata. Strict privacy aggregation and configurable small-group suppression, using the same setting and breakdown rules as PRD-018 exports.

## 7. User Interface Requirements
Administrator Analytics Dashboard with date-range picker, summary cards (including rule-based resolution rate), trend and warning-sign charts, and accessible chart alternatives.

## 8. Data Requirements
Uses only aggregated scan details and active-account counts. Never uses raw email or link content.

## 9. Business Rules
The small-group setting defaults to 5 distinct users and may be set to 1 for demonstrations. It applies to risk-level, input-type, and warning-sign breakdowns in this dashboard and PRD-018 exports. Training metrics appear only if PRD-011/012 are available.

## 10. Acceptance Criteria
1. Given an Administrator selecting a 30-day range, when loaded, then scan counts, rule-based resolution percentages, and AI unavailable rates match the scan history.
2. Given any dashboard view, when inspected, then no individual user identity or raw submission appears.
3. Given a standard user requesting analytics, when access is checked, then access is refused and recorded.
4. Given a breakdown with fewer users than the configured threshold, when displayed, then it is suppressed; the same threshold is applied to PRD-018 exports.

## 11. Error Handling and Edge Cases
Handle invalid custom date ranges, empty date ranges, and unauthorised access clearly.

## 12. In Scope
Date-range selector, summary tiles, risk and warning-sign charts, configurable small-group suppression, and administrator-only access.

## 13. Out of Scope
Individual user drill-downs, CSV export (PRD-018), and real-time push alerts.

## 14. Dependencies
Requires PRD-002 (administrator access) and PRD-009 (scan details). Unlocks PRD-018.

## 15. Success Criteria
Checks verify aggregation accuracy, resolution-rate calculations, small-group suppression, and strict administrator-only access.

## 16. Problem
Administrators need privacy-safe visibility into platform-wide detection patterns and service availability.

## 17. User Journeys
An administrator chooses a date range, reviews aggregated trends, and exports compatible summaries through PRD-018.

## 18. Assumptions
Only aggregated data is shown. One configurable group-size setting applies consistently to dashboard and export breakdowns.

## 19. Telemetry
Record selected date ranges and report views without exposing individual users or submitted content.
