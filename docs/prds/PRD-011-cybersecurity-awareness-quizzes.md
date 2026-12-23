# PRD-011: Cybersecurity Awareness Quizzes

| Field | Value |
| :--- | :--- |
| **Phase & Deliverable** | Phase 3: Learning, training, and AI-powered cybersecurity assistance |
| **Release** | Later |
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
| **FR-003** | Keep correct answers server-side until the user submits the completed quiz. |
| **FR-004** | Upon submission, display total score, right/wrong breakdown, explanations for every question, and links to related lessons. |
| **FR-005** | Allow unlimited retakes while retaining attempt history to measure improvement. |
| **FR-006** | Provide Administrators with quiz management tools; editing a published quiz must not alter historical scores. |

## 6. Non-Functional Requirements
Loads within 2 seconds; WCAG-aligned keyboard navigation; encouraging, non-shaming feedback copy.

## 7. User Interface Requirements
Quiz directory, single-question runner with progress bar, post-submission review screen, and Admin Quiz Editor.

## 8. Data Requirements
Deferred schema extension: QUIZ and QUIZ_ATTEMPT tables are intentionally omitted from the 5-table MVP PostgreSQL schema and will be introduced via Alembic migration when this Later PRD is implemented.

## 9. Business Rules
Every quiz question must include a plain-language explanation before publishing. Individual scores remain private to the user.

## 10. Acceptance Criteria
1. Given a published quiz completed by a user, when submitted, then the score and per-question explanations display and the attempt is recorded.
2. Given an in-progress quiz, when network responses are inspected, then correct answer keys are not exposed.
3. Given a standard user attempting to access the quiz editor, then HTTP 403 is returned.

## 11. Error Handling and Edge Cases
Handle incomplete quiz submissions, unpublished quiz access, and invalid quiz IDs gracefully.

## 12. In Scope
Quiz runner, scoring and explanation review, attempt history, and Admin quiz editor (via post-MVP schema extension).

## 13. Out of Scope
Timed exams, certificates, public leaderboards, AI-generated questions, and interactive mock-email exercises (PRD-012).

## 14. Dependencies
Requires PRD-010 (categories and lessons) and post-MVP database migration for quiz tables.

## 15. Success Criteria
Automated tests verify server-side grading, answer concealment prior to submission, retake tracking, and admin RBAC.
