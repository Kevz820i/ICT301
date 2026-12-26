# PRD-011: Cybersecurity Awareness Quizzes

Priority: High (MVP, must have)
Build order: 8

| Field | Value |
| :--- | :--- |
| **Phase & Deliverable** | Phase 3: Learning, training, and AI-powered cybersecurity assistance |
| **Release** | MVP |
| **Dependencies** | PRD-010 |
| **Feature Owner** | TBC |
| **Reviewer** | TBC |
| **Status** | Draft for Review |

## 1. Overview
Awareness quizzes enable signed-in users to test their phishing recognition through short multiple-choice and true/false assessments tied to Learning Centre categories, receiving immediate scores and per-question explanations.

## 2. Objective
Reinforce cybersecurity learning through active recall and immediate constructive feedback so users retain practical threat-spotting skills.

## 3. User Roles
Authenticated User (take published quizzes and review own scores). Administrator (create, edit, publish, and unpublish quizzes).

## 4. User Stories
1. As a signed-in user, I want to take short phishing awareness quizzes and read explanations for every answer so that I can close my knowledge gaps.
2. As an administrator, I want to publish topic-specific quizzes linked to Learning Centre categories.

## 5. Functional Requirements

| ID | Requirement |
| :--- | :--- |
| **FR-001** | List published quizzes with category, question count, and the user's latest and best scores. |
| **FR-002** | Present one question at a time (multiple choice or true/false) with a clear progress indicator. |
| **FR-003** | Keep correct answers hidden until the user submits the completed quiz. |
| **FR-004** | Upon submission, display total score, right/wrong breakdown, explanations for every question, and links to related lessons. |
| **FR-005** | Allow unlimited retakes while retaining attempt history to measure improvement. |
| **FR-006** | Provide Administrators with quiz management tools; editing a published quiz must not alter historical scores. |

## 6. Non-Functional Requirements
Loads within 2 seconds; supports keyboard navigation; uses encouraging, non-shaming feedback.

## 7. User Interface Requirements
Quiz directory, single-question runner with progress bar, post-submission review screen, and Admin Quiz Editor.

## 8. Data Requirements
Quiz and attempt records extend the five core data sets when this PRD is implemented.

## 9. Business Rules
Every quiz question must include a plain-language explanation before publishing. Individual scores remain private to the user.

## 10. Acceptance Criteria
1. Given a published quiz completed by a user, when submitted, then the score and per-question explanations display and the attempt is recorded.
2. Given an in-progress quiz, when network responses are inspected, then correct answer keys are not exposed.
3. Given a standard user attempting to access the quiz editor, then access is refused.

## 11. Error Handling and Edge Cases
Handle incomplete quiz submissions, unpublished quiz access, and invalid quiz IDs gracefully.

## 12. In Scope
Quiz runner, scoring and explanation review, attempt history, and administrator quiz editor (via an extension to the core data sets).

## 13. Out of Scope
Timed exams, certificates, public leaderboards, AI-generated questions, and interactive mock-email exercises (PRD-012).

## 14. Dependencies
Requires PRD-010 (categories and lessons) and an extension to the five core data sets.

## 15. Success Criteria
Checks verify answer concealment before submission, score calculation, retake tracking, and administrator-only quiz management.

## 16. Problem
Users need active practice to retain cybersecurity lessons and understand where they need more help.

## 17. User Journeys
A user selects a quiz, answers questions, reviews explanations, and may retake it; an administrator publishes topic-specific quizzes.

## 18. Assumptions
Published quizzes have clear explanations and are linked to Learning Centre categories.

## 19. Telemetry
Record quiz starts, completions, and scores for the user; do not expose individual scores to other users.
