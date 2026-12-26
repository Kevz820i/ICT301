# PRD-007: AI Email Detection (AWS Bedrock and RAG)

Priority: High (MVP, must have)
Build order: 5

| Field | Value |
| :--- | :--- |
| **Phase & Deliverable** | Phase 2: Zero-storage rule-based and AI-powered detection |
| **Release** | MVP |
| **Dependencies** | PRD-005, PRD-006 |
| **Feature Owner** | TBC |
| **Reviewer** | TBC |
| **Status** | Draft for Review |

## 1. Overview
The AI check extends rule-based email screening by analysing ambiguous or medium-risk plain-text emails against trusted guidance in PRD-006. It produces grounded risk assessments, plain-language explanations, and source citations without retaining user input.

## 2. Objective
Detect sophisticated and AI-crafted phishing emails that evade simple heuristics while educating users with clear, source-backed explanations at the moment of risk.

## 3. User Roles
Authenticated User and Administrator (can receive AI-powered assessments for their own submissions). Visitor has no access.

## 4. User Stories
1. As a signed-in user, I want ambiguous emails automatically analysed by AI with a plain-language explanation and trusted citations so that I understand why an email is risky.
2. As a user, I want the platform to fall back safely to rule-based warnings if the AI service is unavailable so that I am never falsely told an email is safe.

## 5. Functional Requirements

| ID | Requirement |
| :--- | :--- |
| **FR-001** | Send ambiguous or medium-risk emails identified by PRD-005 for AI analysis using the trusted guidance in PRD-006. |
| **FR-002** | Allow optional AI checks of otherwise rule-resolved email and link scans within a combined limit of 30 AI checks per user per day across PRD-007 and PRD-008. Automatic escalations count toward this limit. |
| **FR-003** | Treat instructions inside submitted emails as part of the message being checked; do not follow requests to change the check or its result. |
| **FR-004** | Return a risk level, an explanation of up to 150 words, warning signs, 2 to 4 next steps, and citations to trusted guidance. Use the stable warning-sign names in the README Indicator Catalogue. |
| **FR-005** | When rules and AI disagree on risk, show the higher risk and briefly explain the difference. |
| **FR-006** | If AI analysis is unavailable, show the rule result and never present an unresolved medium-risk case as low risk. |
| **FR-007** | Discard the original email after analysis; retain only non-sensitive scan details and whether rules or AI produced the result. |

## 6. Non-Functional Requirements
AI results return within 15 seconds with a visible loading indicator. Target at least 90% phishing detection and under 10% false alarms on the team's labelled test set. No user content is retained or used to train models.

## 7. User Interface Requirements
Integrated result panel showing loading state during AI inference, risk badge, concise explanation, source citations, fallback notice on partial results, contextual lesson links (once PRD-010 exists), and quota counter.

## 8. Data Requirements
Shares only sanitised plain-text content for the duration of analysis; retains non-sensitive scan details and whether rules or AI produced the result.

## 9. Business Rules
Higher risk always wins between rules and AI. Instructions inside emails are never followed. Automatic escalations and user-requested checks share a limit of 30 AI checks per user per day across PRD-007 and PRD-008.

## 10. Acceptance Criteria
1. Given an ambiguous email escalated from the rule-based check, when analysed, then AI returns a risk level, explanation, advice, and citations to trusted guidance, and the original text is discarded.
2. Given an email that tells the checker to mark it safe, when analysed, then that instruction is ignored and phishing warning signs remain visible.
3. Given AI analysis is unavailable, when an unresolved medium-risk email is assessed, then the rule result is shown and low risk is never displayed.
4. Given rules and AI identify warning signs, when results are shown, then they use the same stable names from the README Indicator Catalogue.
5. Given a user reaches the daily limit, when another AI check is requested or escalated, then the user receives the rule result and a clear limit notice.

## 11. Error Handling and Edge Cases
Handle AI service interruptions, unclear results, unavailable guidance, and exceeded daily limits with clear fallback results.

## 12. In Scope
Rule-based and AI assessment, trusted-guidance retrieval, instruction handling, disagreement resolution, the shared daily limit, safe fallback, and non-sensitive scan details.

## 13. Out of Scope
URL/domain/sender checks (PRD-008), storing original email text, attachments, and training custom AI models.

## 14. Dependencies
Requires PRD-005 (rule-based checks) and PRD-006 (trusted cybersecurity guidance). Reused as optional AI analysis by PRD-008.

## 15. Success Criteria
Checks cover trusted-guidance citations, instruction handling, quota enforcement, unavailable-service fallback, and zero retention of original emails.

## 16. Problem
Some sophisticated scam messages need more than simple rules to explain their warning signs.

## 17. User Journeys
A user receives an automatic AI check for an uncertain email, reads its guidance, and sees a safe rule result if AI is unavailable or the shared limit is reached.

## 18. Assumptions
PRD-006 provides trusted guidance. Automatic and optional AI checks share the PRD-007/008 limit of 30 per user per day.

## 19. Telemetry
Record risk, stable warning-sign names, result source, and quota usage; never record the original email.
