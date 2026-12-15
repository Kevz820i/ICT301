# PRD-017: Phishing Detection Review Management

| Field | Value |
| :--- | :--- |
| **Phase & Deliverable** | Phase 5: Administration and review |
| **Release** | Later |
| **Dependencies** | PRD-004, PRD-016 |
| **Feature Owner** | TBC |
| **Reviewer** | TBC |
| **Status** | Draft for Review |

## 1. Overview
Review management gives Administrators a structured queue to inspect user feedback reports alongside their SCAN_METADATA telemetry (triggered indicators, risk level, routing method, and user comment), record confirmed or corrected classifications, and notify users without requiring stored raw email text.

## 2. Objective
Close the quality-improvement loop on reported detection errors and maintain an auditable log of confirmed mistakes to guide rule and knowledge-base tuning.

## 3. User Roles
Administrator (review, classify, and resolve reports). Standard User and Visitor (strictly refused).

## 4. User Stories
1. As an administrator, I want to review reported scans oldest-first and record whether the classification was accurate so we can tune our pre-filter rules.
2. As an administrator, I want to add a clear resolution note so the reporting user receives transparent feedback.

## 5. Functional Requirements

| ID | Requirement |
| :--- | :--- |
| **FR-001** | Display a review queue of submitted feedback reports ordered oldest-first, filterable by status, reason, and date. |
| **FR-002** | Show the associated SCAN_METADATA (input_type, risk_level, triggered_indicators, resolved_by, scanned_at) alongside the user's reason and comment. |
| **FR-003** | Allow Administrators to mark reports IN_REVIEW, confirm the original risk level or record a corrected risk level, add an outcome note, and mark RESOLVED. |
| **FR-004** | Preserve the original SCAN_METADATA record unchanged; store the admin correction separately. |
| **FR-005** | List resolved reports where the risk level was corrected in a 'Confirmed Mistakes' summary view. |
| **FR-006** | Log every review decision in SECURITY_AUDIT_LOGS and refuse non-administrator access. |

## 6. Non-Functional Requirements
Full traceability of every review decision; adheres to zero-storage (no raw email bodies exposed).

## 7. User Interface Requirements
Admin Review Queue table, detail review drawer showing metadata indicators and user comment, correction selector, outcome note input, and Confirmed Mistakes tab.

## 8. Data Requirements
Reads SCAN_METADATA and DETECTION_FEEDBACK; updates review status, corrected classification, and outcome note; logs decisions to SECURITY_AUDIT_LOGS.

## 9. Business Rules
Original detection metadata is never overwritten. Resolution requires either confirming or correcting the risk level.

## 10. Acceptance Criteria
1. Given submitted reports, when an Administrator opens the queue, then reports appear oldest-first.
2. Given a report resolved with a corrected risk level, then SCAN_METADATA stays unchanged, the correction appears in Confirmed Mistakes, and the user sees the outcome note.
3. Given a standard USER calling review endpoints, then HTTP 403 is returned.

## 11. Error Handling and Edge Cases
Handle already-resolved reports, missing resolution notes, and non-existent report IDs cleanly.

## 12. In Scope
Admin review queue, metadata-based inspection, correction recording, Confirmed Mistakes view, and audit logging.

## 13. Out of Scope
Automated rule rewriting, automated AI retraining, and storing raw email text for review.

## 14. Dependencies
Requires PRD-004 and PRD-016.

## 15. Success Criteria
Tests verify queue ordering, non-destructive correction storage, user status propagation, and audit logging.
