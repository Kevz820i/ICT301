# PRD-008: Suspicious URL, Domain, and Sender Detection

| Field | Value |
| :--- | :--- |
| **Phase & Deliverable** | Phase 2: Zero-storage rule-based and AI-powered detection |
| **Release** | MVP |
| **Dependencies** | PRD-007 |
| **Feature Owner** | TBC |
| **Reviewer** | TBC |
| **Status** | Draft for Review |

## 1. Overview
This feature allows signed-in users to check a standalone web address (URL), bare domain name, or sender email address (mail ID). Every input is converted to inert plain text before scanning, evaluated statically without ever visiting the target site, optionally escalated to AI, and discarded immediately after metadata is recorded.

## 2. Objective
Protect users against SMS, QR code, and social media phishing links or spoofed sender addresses while ensuring malicious URLs cannot execute scripts or trigger outbound connections from the web app.

## 3. User Roles
Authenticated User and Administrator (can scan URLs, domains, and sender addresses). Visitor has no access.

## 4. User Stories
1. As a signed-in user, I want to paste a suspicious link, bare domain, or sender email address to check if it is safe without the platform opening the site.
2. As a security engineer, I want every submitted URL converted to plain text before scanning so malicious scripts cannot compromise the web application.

## 5. Functional Requirements

| ID | Requirement |
| :--- | :--- |
| **FR-001** | Accept a single input up to 2,000 characters representing a full URL, bare domain, or standalone email address (mail ID). |
| **FR-002** | Convert the input to inert plain text and strip any embedded HTML/scripts before validation or scanning. |
| **FR-003** | Auto-detect input type (URL, DOMAIN, or SENDER) and reject invalid strings (e.g., plain sentences or phone numbers) locally. |
| **FR-004** | Never fetch, resolve live webpage content, or follow HTTP redirects for any submitted URL or domain. |
| **FR-005** | Run Stage 1 static heuristics checking look-alike brand spellings, raw IP hostnames, high-risk TLDs, excessive subdomains, @ obfuscation, known URL shorteners, missing HTTPS, and suspicious sender domains. |
| **FR-006** | Escalate ambiguous inputs to Stage 2 Bedrock RAG (sharing the 30/day quota from PRD-007) with safe fallback to Stage 1 rules. |
| **FR-007** | Display the inspected string strictly as non-clickable plain text with suspicious segments highlighted and explained. |
| **FR-008** | Purge the submitted URL/domain/sender from memory immediately; save only metadata (input_type='URL'|'DOMAIN'|'SENDER', risk_level, triggered_indicators, resolved_by) in SCAN_METADATA. |

## 6. Non-Functional Requirements
Stage 1 checks complete within 2 seconds; Stage 2 AI completes within 15 seconds. Zero outbound requests to user-submitted domains. Zero raw URLs stored in PostgreSQL.

## 7. User Interface Requirements
Check a Link, Domain, or Sender page with single smart input box, zero-storage privacy notice, non-clickable highlighted result display, plain-language explanations, and related lesson links.

## 8. Data Requirements
Processes raw URL/domain/sender strictly in volatile memory and discards it immediately; writes metadata-only row to SCAN_METADATA.

## 9. Business Rules
Shortened URLs are flagged as opaque rather than expanded by visiting them. Submitted strings are never rendered inside anchor tags.

## 10. Acceptance Criteria
1. Given a typosquatted domain or spoofed sender address, when submitted, then it is converted to plain text, classified with highlighted indicators, and only metadata is saved.
2. Given a URL containing an embedded script payload, when submitted, then the script is stripped and never executes.
3. Given an invalid string such as a phone number, when submitted, then local validation rejects it with no AI call or DB write.

## 11. Error Handling and Edge Cases
Handle malformed URLs, oversized inputs (>2,000 chars), Bedrock timeouts (fallback to Stage 1), and daily quota limits cleanly.

## 12. In Scope
URL/domain/sender auto-detection, plain-text defanging, static heuristics, Stage 2 AI escalation, non-clickable results, and metadata persistence.

## 13. Out of Scope
Live webpage crawling, screenshot capture, redirect expansion, bulk URL scanning, and browser extensions.

## 14. Dependencies
Requires PRD-007 (shared Bedrock RAG service, fallback pattern, and daily quota). Feeds PRD-009 and PRD-015.

## 15. Success Criteria
Automated tests verify URL/domain/sender detection, script defanging, zero outbound HTTP requests to submitted links, and metadata-only DB records.
