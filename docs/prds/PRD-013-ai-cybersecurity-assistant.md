# PRD-013: AI Cybersecurity Assistant

| Field | Value |
| :--- | :--- |
| **Phase & Deliverable** | Phase 3: Learning, training, and AI-powered cybersecurity assistance |
| **Release** | Later |
| **Dependencies** | PRD-002, PRD-006 |
| **Feature Owner** | TBC |
| **Reviewer** | TBC |
| **Status** | Draft for Review |

## 1. Overview
The AI Cybersecurity Assistant provides a session-scoped Q&A interface where signed-in users can ask general online safety questions and receive plain-language answers grounded strictly in the curated Amazon Bedrock Knowledge Base, without persisting chat transcripts.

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
| **FR-002** | Retrieve relevant context from the PRD-006 Bedrock Knowledge Base and return plain-language answers with source citations. |
| **FR-003** | State clearly when the Knowledge Base does not cover a question instead of fabricating an answer. |
| **FR-004** | Politely decline off-topic or harmful prompts and redirect email/URL scanning requests to PRD-005/008. |
| **FR-005** | Enforce daily per-user usage limits and display a clear unavailable notice if Bedrock fails. |
| **FR-006** | Discard conversation history when the session ends; never persist chat transcripts to PostgreSQL. |

## 6. Non-Functional Requirements
Responses return within 15 seconds with a typing/loading indicator. Strict prompt-injection and off-topic guardrails. Zero chat persistence.

## 7. User Interface Requirements
Chat workspace with starter question chips, message thread, inline citation tags, disclaimer banner, and Clear Session button.

## 8. Data Requirements
Reads indexed documents via Amazon Bedrock Knowledge Base (managed by KNOWLEDGE_DOCUMENTS); zero database writes for user chat transcripts.

## 9. Business Rules
Assistant only answers defensive cybersecurity questions grounded in approved library sources.

## 10. Acceptance Criteria
1. Given a cybersecurity question covered by the library, when asked, then a plain-language answer with citations is returned.
2. Given an off-topic or malicious request, when asked, then it is politely declined.
3. Given a session ends or page refreshes, then no chat transcript is stored in PostgreSQL.

## 11. Error Handling and Edge Cases
Handle empty prompts, oversized prompts, Bedrock outages, and daily quota limits gracefully.

## 12. In Scope
Session-only RAG chat UI, starter prompts, citations, guardrails, and daily quota.

## 13. Out of Scope
Persistent chat history, scanning emails/URLs inside chat, voice input, and file attachments.

## 14. Dependencies
Requires PRD-002 and PRD-006 (populated Bedrock Knowledge Base).

## 15. Success Criteria
Tests confirm grounded citations, off-topic refusal, Bedrock failure handling, and zero transcript storage.
