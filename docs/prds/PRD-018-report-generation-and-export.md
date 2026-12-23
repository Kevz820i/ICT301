# PRD-018: Report Generation and Export

| Field | Value |
| :--- | :--- |
| **Phase & Deliverable** | Phase 5: Administration and review |
| **Release** | Later |
| **Dependencies** | PRD-015 |
| **Feature Owner** | TBC |
| **Reviewer** | TBC |
| **Status** | Draft for Review |

## 1. Overview
This feature enables Administrators to configure, preview, and download strictly aggregated CSV reports covering daily detection trends, pre-filter efficiency, and top warning signs for external analysis or stakeholder reporting.

## 2. Objective
Provide portable, privacy-safe summary exports in standard CSV format with zero personal data and protection against spreadsheet formula injection.

## 3. User Roles
Administrator (configure, preview, and download CSV reports). Standard User and Visitor (strictly refused).

## 4. User Stories
1. As an administrator, I want to preview and export a monthly CSV summary of daily detections and pre-filter resolution rates so I can include accurate figures in stakeholder reports.

## 5. Functional Requirements

| ID | Requirement |
| :--- | :--- |
| **FR-001** | Allow Administrators to choose report type (Daily Detection Summary or Warning Sign Summary), date range (up to 12 months), and input_type/risk_level filters. |
| **FR-002** | Daily Detection Summary outputs per day: total checks, counts by input_type, counts by risk_level, and pre-filter vs. AI resolution counts. |
| **FR-003** | Warning Sign Summary outputs per triggered indicator: frequency and percentage of HIGH-risk scans. |
| **FR-004** | Display an on-screen preview of the first 20 rows before download. |
| **FR-005** | Generate CSV downloads named with report type and date range containing strictly aggregated totals and zero user PII. |
| **FR-006** | Sanitise all exported CSV cells to neutralise spreadsheet formula injection (e.g., leading =, +, -, @ characters). |
| **FR-007** | Record every report export in SECURITY_AUDIT_LOGS. |

## 6. Non-Functional Requirements
Exports generate within 5 seconds for up to 12 months of metadata. Zero PII or raw submissions in exported files.

## 7. User Interface Requirements
Report Export panel with report-type selector, date-range picker, filter checkboxes, 20-row preview table, and Download CSV button.

## 8. Data Requirements
Reads aggregated metrics from SCAN_METADATA; appends REPORT_EXPORT events to SECURITY_AUDIT_LOGS.

## 9. Business Rules
Maximum report span is 12 months per export. Exports never list individual user emails, names, or scan IDs.

## 10. Acceptance Criteria
1. Given an Administrator exporting a 30-day Daily Detection Summary, when downloaded, then CSV totals match PRD-015, contain zero PII, and create an audit log entry.
2. Given a cell value beginning with '=', when exported, then it is safely escaped against spreadsheet formula execution.
3. Given a date range exceeding 12 months, when requested, then validation rejects it.

## 11. Error Handling and Edge Cases
Handle empty date ranges (export headers only or clear message), >12-month ranges, and non-admin requests.

## 12. In Scope
Report builder, 20-row preview, Daily Detection and Warning Sign CSV exports, formula-injection escaping, and audit logging.

## 13. Out of Scope
PDF exports, scheduled email delivery, and user-level raw data exports.

## 14. Dependencies
Requires PRD-015 (aggregated analytics queries).

## 15. Success Criteria
Automated tests verify CSV schema, totals parity with PRD-015, formula-injection protection, and RBAC.
