# PRD-010: Cybersecurity Learning Centre

| Field | Value |
| :--- | :--- |
| **Phase & Deliverable** | Phase 3: Learning, training, and AI-powered cybersecurity assistance |
| **Release** | MVP |
| **Dependencies** | PRD-004 |
| **Feature Owner** | TBC |
| **Reviewer** | TBC |
| **Status** | Draft for Review |

## 1. Overview
The Cybersecurity Learning Centre provides short, plain-English educational lessons organised by phishing category. Administrators author, preview, publish, and unpublish lessons in PostgreSQL, while signed-in users browse lessons and reach them directly from contextual links on phishing scan results.

## 2. Objective
Translate real-time phishing detection into lasting user resilience through accessible, bite-sized education linked directly to triggered warning signs.

## 3. User Roles
Authenticated User (browse and read published lessons). Administrator (create, edit, preview, publish, and unpublish lessons). Visitor (redirected to sign-in).

## 4. User Stories
1. As a signed-in user, I want to read short lessons matched to the warning signs found in my scan so that I can spot similar scams independently.
2. As an administrator, I want to draft, preview, and publish cybersecurity lessons without modifying application code.

## 5. Functional Requirements

| ID | Requirement |
| :--- | :--- |
| **FR-001** | Allow signed-in users to browse and filter PUBLISHED lessons by category. |
| **FR-002** | Display lesson title, category, summary, estimated reading time, sanitised body content, and updated_at date. |
| **FR-003** | Provide Administrators with a lesson editor to create, edit, preview, publish, and unpublish lessons. |
| **FR-004** | Restrict DRAFT lessons strictly to Administrators; publishing makes a lesson immediately visible to users. |
| **FR-005** | Sanitise all lesson body content before storage and rendering (body_sanitised) to prevent XSS or hidden script execution. |
| **FR-006** | Map triggered scan indicators (PRD-005, 007, 008) to relevant 'Learn more' lesson links on result screens. |
| **FR-007** | Refuse non-administrator access to all lesson management endpoints. |

## 6. Non-Functional Requirements
Plain-English readability, keyboard and screen-reader accessibility, and page loads under 2 seconds. Strict HTML sanitisation on all authored content.

## 7. User Interface Requirements
Learning Centre directory with category filters and reading-time badges, clean article reader view, and an Admin Lesson CMS with draft/published tabs and preview mode.

## 8. Data Requirements
Reads and writes LESSONS (lesson_id, author_id, title, category, summary, body_sanitised, reading_time_mins, status, updated_at). Note: per-user completion tracking is excluded from the 5-table MVP schema.

## 9. Business Rules
Only PUBLISHED lessons are visible to standard users. Unpublishing hides a lesson immediately without deleting it.

## 10. Acceptance Criteria
1. Given an Administrator publishing a draft lesson, when a standard user opens the Learning Centre, then the lesson appears under its category.
2. Given a DRAFT lesson, when a standard user requests its URL or API endpoint, then access is refused.
3. Given a scan result flagging a look-alike domain, when displayed, then a related Learning Centre lesson link appears.

## 11. Error Handling and Edge Cases
Handle missing required lesson fields, malicious HTML input (sanitised cleanly), invalid lesson IDs, and unauthorised CMS access.

## 12. In Scope
User lesson directory and reader, Admin CMS (create/edit/preview/publish/unpublish), HTML sanitisation, and contextual links from scan results.

## 13. Out of Scope
Per-user completion progress table (excluded from MVP 5-table schema), quizzes (PRD-011), video hosting, and AI-generated lessons.

## 14. Dependencies
Requires PRD-004 (Administrator role). Unlocks PRD-011 and PRD-012.

## 15. Success Criteria
Automated tests verify admin CRUD, draft isolation, XSS sanitisation, and contextual lesson mapping from detection results.
