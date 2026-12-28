# PRD-010: Cybersecurity Learning Centre

Priority: High (MVP, must have)
Build order: 7

| Field | Value |
| :--- | :--- |
| **Phase & Deliverable** | Phase 3: Learning, training, and AI-powered cybersecurity assistance |
| **Release** | MVP |
| **Dependencies** | PRD-002 |
| **Feature Owner** | TBC |
| **Reviewer** | TBC |
| **Status** | Draft for Review |

## 1. Overview
The Cybersecurity Learning Centre provides short, plain-English lessons organised by phishing category. Administrators author, preview, publish, and unpublish lessons, while signed-in users browse them and reach them through relevant scan results.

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
| **FR-001** | Allow signed-in users to browse and filter published lessons by category. |
| **FR-002** | Display lesson title, category, summary, estimated reading time, safe lesson content, and last updated date. |
| **FR-003** | Provide Administrators with tools to create, edit, preview, publish, and unpublish lessons. |
| **FR-004** | Keep drafts visible only to Administrators; publishing makes a lesson immediately visible to users. |
| **FR-005** | Remove unsafe or active content from lessons before display. |
| **FR-006** | Match warning signs from PRD-005, PRD-007, and PRD-008 to relevant lessons using the stable names in the README Indicator Catalogue. |
| **FR-007** | Refuse non-administrator access to lesson management. |

## 6. Non-Functional Requirements
Plain-English readability, keyboard and screen-reader accessibility, and page loads under 2 seconds. Remove unsafe lesson content before display.

## 7. User Interface Requirements
Learning Centre directory with category filters and reading-time badges, clean article reader view, and administrator lesson tools with draft/published views and preview.

## 8. Data Requirements
Stores lesson title, author, category, summary, safe content, reading time, publication status, and last updated date. Per-user completion tracking is not included in the five core data sets.

## 9. Business Rules
Only published lessons are visible to standard users. Unpublishing hides a lesson immediately without deleting it.

## 10. Acceptance Criteria
1. Given an Administrator publishing a draft lesson, when a standard user opens the Learning Centre, then the lesson appears under its category.
2. Given a draft lesson, when a standard user tries to view it, then access is refused.
3. Given a scan result flagging a look-alike domain, when displayed, then a related lesson link appears using the matching stable warning-sign name.

## 11. Error Handling and Edge Cases
Handle missing lesson details, unsafe lesson content, invalid lesson references, and unauthorised management access.

## 12. In Scope
User lesson directory and reader, administrator lesson management, safe lesson display, and contextual links from scan results.

## 13. Out of Scope
Per-user lesson completion tracking, quizzes (PRD-011), video hosting, and AI-generated lessons.

## 14. Dependencies
Requires PRD-002 (administrator access). Unlocks PRD-011 and PRD-012.

## 15. Success Criteria
Checks verify lesson management, draft isolation, safe content, and contextual lesson links from scan results.

## 16. Problem
Users need short, relevant guidance that helps turn scan results into lasting cybersecurity awareness.

## 17. User Journeys
A user follows a warning-sign link to a lesson; an administrator drafts and publishes relevant guidance.

## 18. Assumptions
Administrators are established and checked through PRD-002. Lessons use the stable warning-sign names in the README Indicator Catalogue.

## 19. Telemetry
Record lesson views and publication changes without recording scan content or personal reading notes.
