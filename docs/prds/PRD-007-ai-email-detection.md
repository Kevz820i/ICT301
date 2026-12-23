# PRD-007: AI-Powered Email Phishing Detection

| Field | Value |
| :--- | :--- |
| **Phase & Deliverable** | Phase 2: Zero-storage rule-based and AI-powered detection |
| **Release** | MVP |
| **Dependencies** | PRD-005, PRD-006 |
| **Feature Owner** | TBC |
| **Reviewer** | TBC |
| **Status** | Draft for Review |

## 1. Overview
Stage 2 extends rule-based email screening by escalating ambiguous or Medium-risk sanitised plain-text emails (and optional user-requested deep scans within daily quotas) to Amazon Bedrock RAG, producing grounded risk assessments, plain-language explanations, and source citations without persisting user input.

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
| **FR-001** | Automatically escalate emails flagged as ambiguous/MEDIUM by PRD-005 (in sanitised plain text) to Amazon Bedrock RetrieveAndGenerate. |
| **FR-002** | Allow users to optionally request Stage 2 AI analysis on locally resolved emails within a per-user daily quota (default 30/day across PRD-007 and PRD-008). |
| **FR-003** | Isolate submitted plain-text email content as untrusted data to resist prompt injection embedded inside malicious messages. |
| **FR-004** | Return a structured assessment: combined risk level (LOW, MEDIUM, HIGH), plain-language explanation (up to 150 words), triggered warning signs, 2 to 4 actionable next steps, and cited Knowledge Library sources. |
| **FR-005** | When Stage 1 rules and Stage 2 AI disagree on risk level, display the higher risk level and briefly note the discrepancy. |
| **FR-006** | If Amazon Bedrock times out or fails, fall back safely to the Stage 1 rule verdict marked resolved_by='PARTIAL'; never default to LOW risk. |
| **FR-007** | Discard raw email content from volatile memory immediately after response delivery; save only metadata in SCAN_METADATA with resolved_by='AI' or 'PARTIAL'. |

## 6. Non-Functional Requirements
AI results return within 15 seconds with a visible loading indicator. Target at least 90% phishing detection rate and under 10% false alarms on the team's labelled test set. Zero user content is persisted or used for model training.

## 7. User Interface Requirements
Integrated result panel showing loading state during AI inference, risk badge, concise explanation, source citations, fallback notice on partial results, contextual lesson links (once PRD-010 exists), and quota counter.

## 8. Data Requirements
Sends sanitised plain-text input ephemerally to Bedrock over IAM-authenticated HTTPS; stores metadata-only record in SCAN_METADATA (resolved_by='AI' or 'PARTIAL').

## 9. Business Rules
Higher risk always wins between rules and AI. Prompt instructions inside emails must be ignored. Daily AI quota prevents runaway AWS Bedrock spend.

## 10. Acceptance Criteria
1. Given an ambiguous email escalated from Stage 1, when analysed, then Bedrock returns a risk level, explanation, advice, and citations, and raw text is discarded.
2. Given an email containing prompt-injection text instructing the AI to mark it safe, when analysed, then the injection is ignored and phishing indicators remain flagged.
3. Given a Bedrock timeout, when analysed, then the UI shows a partial rule-based result (resolved_by='PARTIAL') and never defaults to LOW.

## 11. Error Handling and Edge Cases
Handle Bedrock throttling, network timeouts, malformed model output, empty KB retrieval, and exceeded daily quotas gracefully with fallback results.

## 12. In Scope
Two-stage escalation orchestration, Bedrock RAG integration, prompt-injection isolation, disagreement resolution, daily quota, safe fallback, and metadata persistence.

## 13. Out of Scope
URL/domain/sender checks (PRD-008), storing raw email text, attachments, and fine-tuning foundation models.

## 14. Dependencies
Requires PRD-005 (sanitisation and Stage 1 rules) and PRD-006 (populated Bedrock Knowledge Base). Reused by PRD-008.

## 15. Success Criteria
Automated tests cover normal RAG inference, prompt-injection resilience, quota enforcement, Bedrock failure fallback, and zero raw-text storage.
