# PRD-012: Interactive Phishing Awareness Training

| Field | Value |
| :--- | :--- |
| **Phase & Deliverable** | Phase 3: Learning, training, and AI-powered cybersecurity assistance |
| **Release** | Later |
| **Dependencies** | PRD-010 |
| **Feature Owner** | TBC |
| **Reviewer** | TBC |
| **Status** | Draft for Review |

## 1. Overview
Interactive training presents safe, fictional mock emails, SMS messages, and webpage previews where users click suspicious regions, classify the example as Phishing or Legitimate, and receive visual feedback on found, missed, and wrongly flagged cues.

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
| **FR-003** | Ensure no link or button inside a simulated artifact ever navigates outside the exercise sandbox. |
| **FR-004** | Upon submitting selected clues and overall verdict, highlight found, missed, and wrongly flagged cues with short explanations. |
| **FR-005** | Include roughly one legitimate example per three exercises to calibrate discrimination. |
| **FR-006** | Provide Administrators with tools to author and publish exercises. |

## 6. Non-Functional Requirements
Zero external navigation or script execution inside simulated examples; keyboard accessible hotspots; loads within 2 seconds.

## 7. User Interface Requirements
Exercise library, interactive sandboxed message viewer with toggleable highlight regions, verdict selector, visual feedback overlay, and Admin Exercise Builder.

## 8. Data Requirements
Deferred schema extension: exercise definitions and user training attempt tables will be added via migration when this Later PRD is scheduled.

## 9. Business Rules
Exercises must use fictional brands and synthetic data only (no real company trademarks or real user emails).

## 10. Acceptance Criteria
1. Given a user submitting clue selections and a verdict, when graded, then found, missed, and false-flagged clues display with explanations.
2. Given any button or link inside a simulated email, when clicked, then no external URL is opened.

## 11. Error Handling and Edge Cases
Handle submission without a verdict, missing exercise IDs, and unauthorised admin edits cleanly.

## 12. In Scope
Sandboxed spot-the-phish exercises, clue feedback, legitimate calibration examples, and Admin builder.

## 13. Out of Scope
Sending simulated phishing campaigns to real email inboxes, real brand trademarks, and timed leaderboards.

## 14. Dependencies
Requires PRD-010 and post-MVP database migration.

## 15. Success Criteria
Automated tests verify sandbox link isolation, grading logic, keyboard accessibility, and RBAC.
