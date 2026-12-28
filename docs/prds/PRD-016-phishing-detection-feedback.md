# PRD-016: Phishing Detection Feedback

Priority: High (MVP, must have)
Build order: 12

| Field | Value |
| :--- | :--- |
| **Phase & Deliverable** | Phase 4: User and admin visibility of activity and feedback |
| **Release** | MVP |
| **Dependencies** | PRD-005, PRD-009 |
| **Feature Owner** | TBC |
| **Reviewer** | TBC |
| **Status** | Draft for Review |

## 1. Overview
Phishing detection feedback allows users to flag a suspected false positive or missed threat on their own scan results, selecting a structured reason and optional short comment while tracking review status.

## 2. Objective
Create a lightweight feedback loop so users can report inaccurate risk classifications and help improve detection rules and trusted guidance.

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
| **FR-004** | Allow only one open feedback report per scan and mark it as submitted. |
| **FR-005** | Provide a 'My Feedback' page showing the user's reports, review status, and administrator outcome note. |
| **FR-006** | Refuse attempts to submit or view feedback on another user's scan. |

## 6. Non-Functional Requirements
Submitting feedback takes at most two clicks plus optional comment. Reports are visible only to the owner and Administrators.

## 7. User Interface Requirements
Report Problem form on result and history pages with a privacy reminder, clear reason choices, comment-length guidance, and a 'My Feedback' status list.

## 8. Data Requirements
Feedback records extend the five core data sets when this PRD is built.

## 9. Business Rules
Users cannot directly alter the original scan result. Duplicate open reports on the same scan are prevented.

## 10. Acceptance Criteria
1. Given a user submitting feedback on their own scan, when saved, then it appears in 'My Feedback' with submitted status.
2. Given an open report on a scan, when the user attempts a second report, then the existing open report is shown.
3. Given a user attempting to report another user's scan, then access is refused.

## 11. Error Handling and Edge Cases
Reject missing reasons, comments exceeding 500 characters, and invalid or unowned scans.

## 12. In Scope
Feedback submission, reason/comment validation, 'My Feedback' list, and ownership checks.

## 13. Out of Scope
Direct score overrides by users, raw email attachment to reports, and lesson feedback.

## 14. Dependencies
Requires PRD-005 (scan results) and PRD-009 (scan history). Unlocks optional PRD-017.

## 15. Success Criteria
Checks confirm feedback submission, duplicate open-report prevention, ownership enforcement, and status display.

## 16. Problem
Users need a safe way to report scans that appear inaccurate and understand whether their report was reviewed.

## 17. User Journeys
A user reports a scan with a reason and optional comment, then checks its review status and outcome.

## 18. Assumptions
Feedback refers only to a user's own scan. The original result remains unchanged; review work is optional under PRD-017.

## 19. Telemetry
Record feedback reason, status, and review outcome without attaching original emails or links.
