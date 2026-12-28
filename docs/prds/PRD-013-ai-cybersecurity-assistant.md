# PRD-013: AI Cybersecurity Assistant

Priority: High (MVP, must have)
Build order: 9

| Field | Value |
| :--- | :--- |
| **Phase & Deliverable** | Phase 3: Learning, training, and AI-powered cybersecurity assistance |
| **Release** | MVP |
| **Dependencies** | PRD-002, PRD-006, PRD-007 |
| **Feature Owner** | TBC |
| **Reviewer** | TBC |
| **Status** | Draft for Review |

## 1. Overview
The AI Cybersecurity Assistant provides a session-only question-and-answer feature where signed-in users can ask general online safety questions and receive plain-language answers grounded in trusted guidance from PRD-006. Chat conversations are not retained.

## 2. Objective
Give users on-demand, source-cited answers to practical cybersecurity questions while maintaining zero storage of user conversations.

## 3. User Roles
Authenticated User and Administrator (can ask questions within daily limits). Visitor has no access.

## 4. User Stories
1. As a signed-in user, I want to ask practical security questions and see which trusted guide the answer came from so that I know what action to take.
2. As a platform operator, I want off-topic or harmful requests declined and chat transcripts discarded when the session ends.

## 5. Functional Requirements

| ID | Requirement |
| :--- | :--- |
| **FR-001** | Provide an 'Ask the Assistant' chat screen with starter prompts and session-scoped follow-up context. |
| **FR-002** | Use relevant guidance from PRD-006 and return a plain-language answer with source citations. |
| **FR-003** | State clearly when the available guidance does not cover a question instead of making up an answer. |
| **FR-004** | Politely decline off-topic or harmful requests and direct email/link scanning requests to PRD-005/008. |
| **FR-005** | Allow up to 20 assistant questions per user per day. This is a separate limit and does not share the PRD-007/008 scan-check pool. Show a clear unavailable notice if AI is unavailable. |
| **FR-006** | Discard conversation history when the session ends; never retain chat transcripts. |

## 6. Non-Functional Requirements
Responses return within 15 seconds with a typing/loading indicator. Refuse requests to bypass safety rules. Do not retain chat history.

## 7. User Interface Requirements
Chat workspace with starter question chips, message thread, inline citation tags, disclaimer banner, and Clear Session button.

## 8. Data Requirements
Uses trusted indexed guidance from PRD-006; makes no stored record of user chat transcripts.

## 9. Business Rules
Assistant only answers defensive cybersecurity questions grounded in approved library sources.

## 10. Acceptance Criteria
1. Given a cybersecurity question covered by trusted guidance, when asked, then a plain-language answer with citations is returned.
2. Given an off-topic or malicious request, when asked, then it is politely declined.
3. Given a session ends or page refreshes, then no chat transcript is retained.
4. Given a user submits a 21st assistant question in one day, then the daily limit notice appears; PRD-007/008 scan checks remain governed by their separate shared limit.

## 11. Error Handling and Edge Cases
Handle empty or oversized questions, unavailable AI, and daily question limits clearly.

## 12. In Scope
Session-only question-and-answer feature, starter questions, citations, safety rules, and a separate daily question limit.

## 13. Out of Scope
Persistent chat history, scanning emails/URLs inside chat, voice input, and file attachments.

## 14. Dependencies
Requires PRD-002, PRD-006 (trusted guidance), and PRD-007 (shared AI assessment capability).

## 15. Success Criteria
Checks confirm guidance citations, off-topic refusal, unavailable-service handling, daily limits, and zero transcript retention.

## 16. Problem
Users need trusted answers to everyday cybersecurity questions without retaining private conversations.

## 17. User Journeys
A user asks a question, reads a cited answer, and can continue within the session until the separate daily limit is reached.

## 18. Assumptions
The assistant uses PRD-006 guidance. Its limit is 20 questions per user per day and is separate from the PRD-007/008 scan limit.

## 19. Telemetry
Record question count, availability, and response outcome only; never retain question text or chat history.
