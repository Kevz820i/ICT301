# PRD-015: Administrator Analytics Dashboard

| Field | Value |
| :--- | :--- |
| **Phase & Deliverable** | Phase 4: User and admin visibility of activity and feedback |
| **Release** | MVP |
| **Dependencies** | PRD-004, PRD-009 |
| **Feature Owner** | TBC |
| **Reviewer** | TBC |
| **Status** | Draft for Review |

## 1. Overview
The Administrator Analytics Dashboard provides platform-wide, strictly aggregated insights derived from SCAN_METADATA and USERS across selectable date ranges, highlighting threat distributions, top warning signs, Stage 1 pre-filter token-saving resolution rates, and AI service availability without exposing any individual user data.

## 2. Objective
Give Administrators operational visibility into phishing trends, two-stage pre-filter cost efficiency, and AI health while upholding zero-storage privacy.

## 3. User Roles
Administrator (full access to aggregated analytics). Standard User and Visitor (strictly refused).

## 4. User Stories
1. As an administrator, I want to monitor total scans, top warning signs, and risk distributions across selectable date ranges so I can prioritise new lessons.
2. As an administrator, I want to track the Stage 1 pre-filter local resolution rate and AI availability rate so I can verify token savings and Bedrock reliability.

## 5. Functional Requirements

| ID | Requirement |
| :--- | :--- |
| **FR-001** | Restrict access strictly to Administrators; refuse and log non-admin requests in SECURITY_AUDIT_LOGS. |
| **FR-002** | Provide date range selection (7 days, 30 days, 90 days, and custom range) updating all metrics accurately. |
| **FR-003** | Display aggregated detection tiles: total scans (by input_type), High-risk share, Stage 1 pre-filter token-saving resolution rate (resolved_by='PREFILTER' vs. 'AI'), and AI unavailable/partial rate (resolved_by='PARTIAL'). |
| **FR-004** | Display charts for daily scan volume by risk_level and top triggered_indicators across the selected range. |
| **FR-005** | Show strictly aggregated totals and percentages; never expose user names, emails, or raw submissions. |
| **FR-006** | Suppress any demographic or breakdown group representing fewer than 5 distinct users to prevent re-identification. |
| **FR-007** | Include a concise plain-language description and accessible data table for every chart. |

## 6. Non-Functional Requirements
Loads within 3 seconds for 90 days of metadata. Strict privacy aggregation and small-group suppression.

## 7. User Interface Requirements
Admin Analytics Dashboard with date-range picker, KPI summary cards (including Pre-Filter Token-Saving Rate), trend and top-indicator charts, and accessible table toggles.

## 8. Data Requirements
Executes read-only SQL aggregation queries over SCAN_METADATA (and active counts from USERS). Never queries raw email or URL text (which does not exist in the DB).

## 9. Business Rules
Small-group suppression threshold defaults to 5 users. Training metrics appear only if PRD-011/012 are implemented later.

## 10. Acceptance Criteria
1. Given an Administrator selecting a 30-day range, when loaded, then scan counts, pre-filter resolution percentages, and partial AI rates match SCAN_METADATA.
2. Given any dashboard view or API payload, when inspected, then no individual user identity or raw submission appears.
3. Given a standard USER calling the analytics endpoint, when called, then HTTP 403 is returned and logged.

## 11. Error Handling and Edge Cases
Handle invalid custom date ranges, empty date ranges (zero-state charts), and unauthorised access cleanly.

## 12. In Scope
Date-range selector, KPI tiles (including pre-filter token-saving rate and AI health), risk and indicator charts, small-group suppression, and RBAC.

## 13. Out of Scope
Individual user drill-downs, CSV export (PRD-018), and real-time push alerts.

## 14. Dependencies
Requires PRD-004 and PRD-009 (SCAN_METADATA). Unlocks PRD-018.

## 15. Success Criteria
Automated tests verify SQL aggregation accuracy, pre-filter ratio math, small-group suppression, and strict admin RBAC.
