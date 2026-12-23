# PRD-016: Phishing Detection Feedback

| Field | Value |
| :--- | :--- |
| **Phase & Deliverable** | Phase 4: User and admin visibility of activity and feedback |
| **Release** | Later |
| **Dependencies** | PRD-009 |
| **Feature Owner** | TBC |
| **Reviewer** | TBC |
| **Status** | Draft for Review |

## 1. Overview
Phishing detection feedback allows users to flag a suspected false positive or missed threat on any of their own scan metadata records, selecting a structured reason and optional short comment while tracking administrator review status.

## 2. Objective
Create a lightweight feedback loop so users can report inaccurate risk classifications and help the team improve Stage 1 rules and Knowledge Library coverage.

## 3. User Roles
Authenticated User and Administrator (report issues on their own scans and view their own feedback). Visitor has no access.

## 4. User Stories
1. As a signed-in user, I want to report when a legitimate message was rated High risk so that administrators can refine detection rules.
2. As a user, I want to check whether my feedback has been reviewed and read the resolution note.

## 5. Functional Requirements

| ID | Requirement |
| :--- | :--- |
| **FR-001** | Offer a 'Report a problem' action on every scan result and history detail view strictly to the scan owner. |
| **FR-002** | Require a structured reason (Should be higher risk, Should be lower risk, Confusing explanation, Other) and allow an optional comment up to 500 characters. |
| **FR-003** | Advise users not to paste raw personal email content into the comment field to uphold zero-storage privacy. |
| **FR-004** | Allow only one open feedback report per scan_id and save with status SUBMITTED. |
| **FR-005** | Provide a 'My Feedback' page showing the user's reports, status (SUBMITTED, IN_REVIEW, RESOLVED), and admin outcome note. |
| **FR-006** | Refuse attempts to submit or view feedback on another user's scan_id. |

## 6. Non-Functional Requirements
Submitting feedback takes at most two clicks plus optional comment. Reports are visible only to the owner and Administrators.

## 7. User Interface Requirements
Report Problem modal on result/history views with privacy reminder, reason dropdown, 500-char counter, and a 'My Feedback' status list.

## 8. Data Requirements
Deferred schema extension: introduces a DETECTION_FEEDBACK table referencing SCAN_METADATA(scan_id) and USERS(user_id) when this Later PRD is built.

## 9. Business Rules
Users cannot directly alter the original risk_level in SCAN_METADATA. Duplicate open reports on the same scan_id are prevented.

## 10. Acceptance Criteria
1. Given a user submitting feedback on their own scan_id, when saved, then it appears in 'My Feedback' with status SUBMITTED.
2. Given an open report on a scan_id, when the user attempts a second report, then the existing open report is shown.
3. Given a user attempting to report another user's scan_id, then HTTP 403/404 is returned.

## 11. Error Handling and Edge Cases
Reject missing reason, comments exceeding 500 characters, and invalid or unowned scan IDs.

## 12. In Scope
Feedback submission modal, reason/comment validation, 'My Feedback' list, and ownership checks (via post-MVP schema extension).

## 13. Out of Scope
Direct score overrides by users, raw email attachment to reports, and lesson feedback.

## 14. Dependencies
Requires PRD-009 (SCAN_METADATA) and post-MVP migration. Unlocks PRD-017.

## 15. Success Criteria
Tests confirm feedback submission, duplicate open-report prevention, ownership enforcement, and status display.
