# PRD-012: Interactive Phishing Awareness Training

Priority: High (MVP, must have)
Build order: 11

| Field | Value |
| :--- | :--- |
| **Phase & Deliverable** | Phase 3: Learning, training, and AI-powered cybersecurity assistance |
| **Release** | MVP |
| **Dependencies** | PRD-010 |
| **Feature Owner** | TBC |
| **Reviewer** | TBC |
| **Status** | Draft for Review |

## 1. Overview
Interactive training presents safe, fictional mock emails, text messages, and webpage previews where users select suspicious regions, classify the example as phishing or legitimate, and receive feedback on found, missed, and wrongly flagged cues.

## 2. Objective
Provide hands-on visual practice identifying phishing indicators in realistic yet completely safe simulated artifacts.

## 3. User Roles
Authenticated User (complete exercises and view own feedback). Administrator (create, edit, publish, and unpublish exercises).

## 4. User Stories
1. As a signed-in user, I want to inspect safe simulated messages and highlight suspicious clues so that I build practical recognition instincts.
2. As an administrator, I want to mix legitimate examples alongside phishing examples so users learn not to over-flag genuine communications.

## 5. Functional Requirements

| ID | Requirement |
| :--- | :--- |
| **FR-001** | List published interactive exercises filterable by category and difficulty (Easy, Medium, Hard). |
| **FR-002** | Render safe fictional mock messages/pages where interactive hotspot regions can be toggled via mouse or keyboard. |
| **FR-003** | Ensure no link or button inside a simulated example opens a real destination. |
| **FR-004** | Upon submitting selected clues and overall verdict, highlight found, missed, and wrongly flagged cues with short explanations. |
| **FR-005** | Include roughly one legitimate example per three exercises to calibrate discrimination. |
| **FR-006** | Provide Administrators with tools to author and publish exercises. |

## 6. Non-Functional Requirements
Zero external navigation or script execution inside simulated examples; keyboard accessible hotspots; loads within 2 seconds.

## 7. User Interface Requirements
Exercise library, contained practice view with selectable warning signs, verdict selector, visual feedback, and administrator exercise tools.

## 8. Data Requirements
Exercise and training attempt records extend the five core data sets when this PRD is implemented.

## 9. Business Rules
Exercises must use fictional brands and synthetic data only (no real company trademarks or real user emails).

## 10. Acceptance Criteria
1. Given a user submitting clue selections and a verdict, when graded, then found, missed, and false-flagged clues display with explanations.
2. Given any button or link inside a simulated email, when selected, then no external destination is opened.

## 11. Error Handling and Edge Cases
Handle submission without a verdict, missing exercise IDs, and unauthorised admin edits cleanly.

## 12. In Scope
Safe spot-the-phish exercises, clue feedback, legitimate examples, and administrator exercise builder.

## 13. Out of Scope
Sending simulated phishing campaigns to real email inboxes, real brand trademarks, and timed leaderboards.

## 14. Dependencies
Requires PRD-010 and an extension to the five core data sets.

## 15. Success Criteria
Checks verify safe example interactions, grading, keyboard accessibility, and administrator-only exercise management.

## 16. Problem
Users need hands-on practice recognising warning signs in realistic but safe examples.

## 17. User Journeys
A user inspects a fictional message, selects warning signs and a verdict, then reviews what they found or missed.

## 18. Assumptions
Examples use fictional organizations and synthetic details; they never direct users to real sites.

## 19. Telemetry
Record exercise completion and selected warning-sign names without collecting real messages or personal content.
