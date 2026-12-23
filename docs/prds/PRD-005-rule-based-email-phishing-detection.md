# PRD-005: Rule-Based Email Phishing Detection & Pre-Filtering

| Field | Value |
| :--- | :--- |
| **Phase & Deliverable** | Phase 2: Zero-storage rule-based and AI-powered detection |
| **Release** | MVP |
| **Dependencies** | PRD-002 |
| **Feature Owner** | TBC |
| **Reviewer** | TBC |
| **Status** | Draft for Review |

## 1. Overview
This feature delivers the Stage 1 deterministic pre-filtering engine for suspicious emails. It strips executable scripts, converts embedded URLs into inert plain text in volatile memory, screens out negligible inputs, evaluates known phishing heuristics, and saves only non-sensitive metadata while discarding the raw email immediately.

## 2. Objective
Provide fast, deterministic phishing screening that catches obvious threats locally to conserve AI tokens, protects the web app from malicious scripts, and upholds zero-storage user privacy.

## 3. User Roles
Authenticated User and Administrator (can submit emails and view their own scan result). Visitor has no access.

## 4. User Stories
1. As a signed-in user, I want to paste a suspicious email and receive an immediate risk level and plain-language warning signs without my private email being saved.
2. As a platform operator, I want negligible or clear-cut emails resolved locally in Stage 1 so that generative AI tokens are reserved for ambiguous threats.

## 5. Functional Requirements

| ID | Requirement |
| :--- | :--- |
| **FR-001** | Provide an email analysis form accepting body text (20 to 20,000 characters) plus optional sender, subject, and reply-to fields. |
| **FR-002** | Immediately strip active HTML/JavaScript and convert all embedded URLs into inert plain text in volatile memory before any rule runs. |
| **FR-003** | Reject empty, oversized, or negligible-content inputs locally without creating a database record or invoking AI. |
| **FR-004** | Evaluate deterministic rules for urgency/threat cues, credential/payment requests, sender/reply-to mismatches, brand impersonation, and disguised links. |
| **FR-005** | Output a risk level (LOW, MEDIUM, or HIGH), triggered warning signs in plain language, and a routing flag (PREFILTER for clear-cut cases or AI escalation for MEDIUM/ambiguous cases). |
| **FR-006** | Purge raw email text, headers, and URLs from volatile memory immediately after returning the response; never write raw content to PostgreSQL, S3, or logs. |
| **FR-007** | Persist metadata-only telemetry (scan_id, user_id, input_type='EMAIL', risk_level, triggered_indicators, resolved_by, scanned_at) in SCAN_METADATA. |

## 6. Non-Functional Requirements
Stage 1 screening completes within 3 seconds. Deterministic rules yield identical results for identical inputs. Zero raw email content persists on disk or in logs.

## 7. User Interface Requirements
Check an Email workspace with privacy notice (confirming zero storage), input validation, loading state, colour-coded risk badge, non-clickable plain-text indicator list, and next-step advice.

## 8. Data Requirements
Processes raw email strictly in volatile memory and discards it immediately. Writes metadata-only row to SCAN_METADATA linked to the authenticated user_id.

## 9. Business Rules
Submitted links are never visited, fetched, or rendered as clickable anchors. Low risk always displays a reminder that it is guidance, not a 100% guarantee.

## 10. Acceptance Criteria
1. Given a phishing email containing urgency cues, a credential request, and a disguised link, when submitted, then it returns HIGH risk with those warning signs and saves only metadata in SCAN_METADATA.
2. Given an email containing a script tag or clickable URL, when processed, then scripts are stripped, URLs are converted to plain text, and nothing executes.
3. Given a negligible 3-character input, when submitted, then it is rejected locally with no database entry created.

## 11. Error Handling and Edge Cases
Reject empty, short (<20 chars), or oversized (>20,000 chars) inputs with clear inline messages; handle unexpected parsing errors safely without logging raw email text.

## 12. In Scope
Email submission UI, plain-text sanitisation, Stage 1 heuristic pre-filter, ephemeral memory disposal, and SCAN_METADATA persistence.

## 13. Out of Scope
AI explanations (PRD-007), standalone URL/domain/sender checks (PRD-008), file attachments, and mailbox integrations.

## 14. Dependencies
Requires PRD-002. Reused directly by PRD-007 and feeds PRD-009 and PRD-015.

## 15. Success Criteria
Automated tests verify heuristic accuracy, script sanitisation, zero raw-text persistence in PostgreSQL/logs, and metadata recording.
