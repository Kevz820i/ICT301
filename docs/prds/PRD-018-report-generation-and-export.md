# PRD-018: Report Generation and Export

Priority: Nice to have (optional)
Build order: 18

| Field | Value |
| :--- | :--- |
| **Phase & Deliverable** | Phase 5: Administration and review |
| **Release** | Later |
| **Dependencies** | PRD-015 |
| **Feature Owner** | TBC |
| **Reviewer** | TBC |
| **Status** | Draft for Review |

## 1. Overview
This feature enables Administrators to configure, preview, and download aggregated CSV reports covering daily detection trends, rule-based check effectiveness, and top warning signs for stakeholder reporting.

## 2. Objective
Provide portable, privacy-safe summary reports with no personal data and safe handling of exported values.

## 3. User Roles
Administrator (configure, preview, and download CSV reports). Standard User and Visitor (strictly refused).

## 4. User Stories
1. As an administrator, I want to preview and export a monthly CSV summary of daily detections and rule-based check resolution rates so I can include accurate figures in stakeholder reports.

## 5. Functional Requirements

| ID | Requirement |
| :--- | :--- |
| **FR-001** | Allow Administrators to choose report type (Daily Detection Summary or Warning Sign Summary), date range (up to 12 months), and input-type/risk-level filters. |
| **FR-002** | Daily Detection Summary outputs per day: total checks, counts by input type and risk level, and rule-based versus AI result counts. |
| **FR-003** | Warning Sign Summary outputs per warning sign: frequency and percentage of high-risk scans. Apply the stable names in the README Indicator Catalogue. |
| **FR-004** | Display an on-screen preview of the first 20 rows before download. |
| **FR-005** | Generate downloadable reports named with report type and date range containing strictly aggregated totals and no personal data. |
| **FR-006** | Ensure exported values cannot be interpreted as spreadsheet commands. |
| **FR-007** | Record every report export in the security audit history. |
| **FR-008** | Apply the same configurable minimum group size as PRD-015 to risk-level, input-type, and warning-sign breakdowns: default 5 distinct users, or 1 for demonstrations. Suppress smaller groups. |

## 6. Non-Functional Requirements
Exports generate within 5 seconds for up to 12 months of metadata. Zero PII or raw submissions in exported files.

## 7. User Interface Requirements
Report Export panel with report-type selector, date-range picker, filter checkboxes, 20-row preview table, and Download CSV button.

## 8. Data Requirements
Uses aggregated scan details; records exports in the security audit history.

## 9. Business Rules
Maximum report span is 12 months per export. Exports never list individual user emails, names, or scans. Use the PRD-015 group-size setting consistently for each supported breakdown.

## 10. Acceptance Criteria
1. Given an Administrator exporting a 30-day Daily Detection Summary, when downloaded, then CSV totals match PRD-015, contain zero PII, and create an audit log entry.
2. Given a report value that could be interpreted as a spreadsheet command, when exported, then it is made safe.
3. Given a date range exceeding 12 months, when requested, then validation rejects it.
4. Given a breakdown with fewer users than the configured threshold, when exported, then the group is suppressed using the same setting as PRD-015.

## 11. Error Handling and Edge Cases
Handle empty date ranges, ranges longer than 12 months, and non-administrator requests.

## 12. In Scope
Report builder, 20-row preview, Daily Detection and Warning Sign exports, safe report values, consistent small-group suppression, and audit history.

## 13. Out of Scope
Other report formats, scheduled email delivery, and user-level personal data exports.

## 14. Dependencies
Requires PRD-015 (aggregated analytics and the shared group-size setting).

## 15. Success Criteria
Checks verify report contents, totals parity with PRD-015, safe report values, consistent group suppression, and administrator-only access.

## 16. Problem
Administrators need accurate, privacy-safe summaries they can share with stakeholders.

## 17. User Journeys
An administrator selects a report and date range, previews aggregated results, and downloads a privacy-safe report.

## 18. Assumptions
Reports use the same small-group threshold and stable warning-sign names as PRD-015 and the README Indicator Catalogue.

## 19. Telemetry
Record report type, date range, and export outcome without recording individual user details.
