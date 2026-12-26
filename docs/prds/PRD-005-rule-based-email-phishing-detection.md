# PRD-005: Rule-Based Email Phishing Detection & Pre-Filtering

Priority: High (MVP, must have)
Build order: 2

| Field | Value |
| :--- | :--- |
| **Phase & Deliverable** | Phase 2: Zero-storage rule-based and AI-powered detection |
| **Release** | MVP |
| **Dependencies** | PRD-002 |
| **Feature Owner** | TBC |
| **Reviewer** | TBC |
| **Status** | Draft for Review |

## 1. Overview
This feature provides the first, rules-based check for suspicious emails. It removes active content, treats links as plain text, screens out negligible inputs, evaluates common warning signs, records only non-sensitive scan details, and discards the email immediately.

## 2. Objective
Provide fast, consistent phishing checks that catch obvious threats without unnecessary AI analysis, protect users from active message content, and uphold zero-storage privacy.

## 3. User Roles
Authenticated User and Administrator (can submit emails and view their own scan result). Visitor has no access.

## 4. User Stories
1. As a signed-in user, I want to paste a suspicious email and receive an immediate risk level and plain-language warning signs without my private email being saved.
2. As a platform operator, I want negligible or clear-cut emails resolved by rules so that AI analysis is reserved for uncertain threats.

## 5. Functional Requirements

| ID | Requirement |
| :--- | :--- |
| **FR-001** | Provide an email analysis form accepting body text (20 to 20,000 characters) plus optional sender, subject, and reply-to fields. |
| **FR-002** | Remove active content and treat all embedded links as plain text before any rule runs. |
| **FR-003** | Reject empty, oversized, or negligible-content inputs without keeping a scan record or invoking AI. |
| **FR-004** | Evaluate common warning signs, including pressure or threats, requests for credentials or payment, sender/reply-to mismatches, brand impersonation, and disguised links. Use the stable names in the README Indicator Catalogue. |
| **FR-005** | Show a low, medium, or high risk level, warning signs in plain language, and whether a clear result came from rules or needs AI review. |
| **FR-006** | Discard the original email after the result is prepared; never retain its text, addresses, or links in stored records or operational history. |
| **FR-007** | Keep only non-sensitive scan details, such as scan time, input type, risk level, warning-sign names, and whether rules or AI produced the result. |

## 6. Non-Functional Requirements
Rule-based screening completes within 3 seconds. The same input produces consistent results. No email content is retained in stored records or operational history.

## 7. User Interface Requirements
Check an Email workspace with privacy notice (confirming zero storage), input validation, loading state, colour-coded risk badge, non-clickable plain-text indicator list, and next-step advice.

## 8. Data Requirements
Processes the email only for the duration of the scan and then discards it. Retains only non-sensitive scan details associated with the signed-in user.

## 9. Business Rules
Submitted links are never visited or shown as clickable links. Low risk always displays a reminder that it is guidance, not a 100% guarantee. Automatic AI escalations count toward the shared PRD-007/008 limit of 30 AI checks per user per day.

## 10. Acceptance Criteria
1. Given a phishing email containing urgency cues, a credential request, and a disguised link, when submitted, then it returns high risk with those warning signs and saves only non-sensitive scan details.
2. Given an email containing active content or a disguised link, when processed, then unsafe content is removed, links are shown as plain text, and nothing runs.
3. Given a negligible 3-character input, when submitted, then it is rejected without keeping a scan record.
4. Given a medium-risk case that needs AI analysis, when PRD-007 is unavailable, then the rule result is shown and the unresolved case is never shown as low risk.

## 11. Error Handling and Edge Cases
Reject empty, short (<20 chars), or oversized (>20,000 chars) inputs with clear inline messages; handle unexpected parsing errors safely without logging raw email text.

## 12. In Scope
Email submission, safe plain-text handling, rule-based checks, immediate disposal of the email, and non-sensitive scan details.

## 13. Out of Scope
AI explanations (PRD-007), standalone URL/domain/sender checks (PRD-008), file attachments, and mailbox integrations.

## 14. Dependencies
Requires PRD-002. Reused directly by PRD-007 and feeds PRD-009 and PRD-015.

## 15. Success Criteria
Checks verify warning-sign detection, safe handling of active content, zero retention of the original email, and non-sensitive scan records.

## 16. Problem
Users need a quick first check for obvious email scams without storing private messages.

## 17. User Journeys
A signed-in user submits an email, reviews the risk and warning signs, and receives a rules-based result when AI is unavailable.

## 18. Assumptions
Rules can identify clear cases; uncertain cases may benefit from PRD-007. Every warning sign uses a stable name from the README Indicator Catalogue.

## 19. Telemetry
Record scan time, risk, warning-sign names, and result source only; never record email text, addresses, or links.
