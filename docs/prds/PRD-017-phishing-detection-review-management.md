# PRD-017: Phishing Detection Review Management

Priority: Nice to have (optional)
Build order: 16

| Field | Value |
| :--- | :--- |
| **Phase & Deliverable** | Phase 5: Administration and review |
| **Release** | Later |
| **Dependencies** | PRD-004, PRD-016 |
| **Feature Owner** | TBC |
| **Reviewer** | TBC |
| **Status** | Draft for Review |

## 1. Overview
Review management gives Administrators a structured queue to inspect user feedback reports alongside the scan's warning signs, risk level, result source, and user comment. Administrators can record confirmed or corrected classifications and notify users through an in-app status only; no email notifications are sent.

## 2. Objective
Close the quality-improvement loop on reported detection errors and maintain an auditable log of confirmed mistakes to guide rule and knowledge-base tuning.

## 3. User Roles
Administrator (review, classify, and resolve reports). Standard User and Visitor (strictly refused).

## 4. User Stories
1. As an administrator, I want to review reported scans oldest-first and record whether the classification was accurate so we can improve detection rules.
2. As an administrator, I want to add a clear resolution note so the reporting user receives transparent feedback.

## 5. Functional Requirements

| ID | Requirement |
| :--- | :--- |
| **FR-001** | Display a review queue of submitted feedback reports ordered oldest-first, filterable by status, reason, and date. |
| **FR-002** | Show the associated scan's input type, risk level, warning signs, result source, and date alongside the user's reason and comment. |
| **FR-003** | Allow Administrators to mark reports as being reviewed, confirm the original risk level or record a corrected risk level, add an outcome note, and mark reports resolved. |
| **FR-004** | Preserve the original scan result unchanged; store the administrator's correction separately. |
| **FR-005** | List resolved reports where the risk level was corrected in a 'Confirmed Mistakes' summary view. |
| **FR-006** | Record every review decision in the security audit history and refuse non-administrator access. Notify users through in-app status only; do not send email. |

## 6. Non-Functional Requirements
Full traceability of every review decision; adheres to zero-storage (no raw email bodies exposed).

## 7. User Interface Requirements
Admin Review Queue with a review-details view showing warning signs and the user comment, clear correction choices, an outcome note, and a Confirmed Mistakes list.

## 8. Data Requirements
Reads scan and feedback details; updates review status, corrected classification, and outcome note; records decisions in the security audit history.

## 9. Business Rules
Original detection metadata is never overwritten. Resolution requires either confirming or correcting the risk level.

## 10. Acceptance Criteria
1. Given submitted reports, when an Administrator opens the queue, then reports appear oldest-first.
2. Given a report resolved with a corrected risk level, then the original scan result stays unchanged, the correction appears in Confirmed Mistakes, and the user sees the outcome note in-app.
3. Given a standard user requesting review management, then access is refused.

## 11. Error Handling and Edge Cases
Handle already-resolved reports, missing resolution notes, and non-existent report IDs cleanly.

## 12. In Scope
Administrator review queue, scan-detail inspection, correction recording, Confirmed Mistakes view, in-app status updates, and audit history.

## 13. Out of Scope
Automated rule rewriting, automated AI retraining, and storing raw email text for review.

## 14. Dependencies
Requires PRD-004 and PRD-016.

## 15. Success Criteria
Checks verify queue ordering, non-destructive correction storage, in-app status updates, and audit history.

## 16. Problem
Administrators need a consistent way to review user reports and improve detection quality.

## 17. User Journeys
An administrator reviews a report, records a decision, and the user sees the resolution in their in-app feedback status.

## 18. Assumptions
The original scan result remains unchanged. User notifications are in-app status only; email is not used.

## 19. Telemetry
Record review status changes and corrections without retaining original emails or links.
