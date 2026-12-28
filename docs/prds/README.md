# Product Requirements Documents (PRDs)

**Project:** AI-Driven Phishing Detection and Cybersecurity Awareness Platform  
**Version:** 4.0  
**Date:** 26 December 2026  
**Structure:** 21 business-focused PRDs: 16 MVP items (including registration and login prerequisites) and 5 optional features

## Key Architectural Decisions Embedded Across All PRDs
1. **Ephemeral Zero-Storage Processing:** Submitted emails, URLs, bare domains, and sender addresses are processed strictly in volatile memory and discarded immediately after analysis completes. Raw submissions are never persisted to PostgreSQL, Amazon S3, or logs.
2. **Plain-Text Sanitisation and Defanging:** Active HTML/scripts are stripped and URLs are converted to inert plain text prior to scanning or rendering. Submitted links are never visited, fetched, or clickable.
3. **Initial Five-Relation MVP PostgreSQL Schema:** Core MVP persistence starts with five relations: `USERS`, `SCAN_METADATA`, `LESSONS`, `KNOWLEDGE_DOCUMENTS`, and `SECURITY_AUDIT_LOGS`. Quiz, interactive-training, and feedback tables extend the schema through Alembic migrations at their MVP build orders.
4. **Two-Stage Pre-Filter Pipeline:** Stage 1 resolves negligible and clear-cut inputs locally to conserve Amazon Bedrock tokens; Stage 2 escalates ambiguous inputs to Bedrock RAG.

## Master PRD Index

PRD-001 and PRD-002 are foundational MVP prerequisites.

### High priority MVP — build in this order

| PRD | File | Title | Build order | Phase | Release | Dependencies | Owner | Reviewer |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| PRD-001 | [`PRD-001-user-registration.md`](./PRD-001-user-registration.md) | User Registration | Prerequisite | Phase 1: Secure access for users and administrators | MVP | None | Gurkanwal | Gurkanwal |
| PRD-002 | [`PRD-002-user-login-and-logout.md`](./PRD-002-user-login-and-logout.md) | User Login and Logout | Prerequisite | Phase 1: Secure access for users and administrators | MVP | PRD-001 | Gurkanwal | Gurkanwal |
| PRD-021 | [`PRD-021-two-step-verification.md`](./PRD-021-two-step-verification.md) | Two-Step Verification | 1 | Phase 1: Secure access for users and administrators | MVP | PRD-002 | Gurkanwal | Gurkanwal |
| PRD-005 | [`PRD-005-rule-based-email-phishing-detection.md`](./PRD-005-rule-based-email-phishing-detection.md) | Rule-Based Email Phishing Detection & Pre-Filtering | 2 | Phase 2: Zero-storage rule-based and AI-powered detection | MVP | PRD-002 | Gurkanwal | Gurkanwal |
| PRD-008 | [`PRD-008-suspicious-url-domain-sender-detection.md`](./PRD-008-suspicious-url-domain-sender-detection.md) | Suspicious URL, Domain and Sender Detection | 3 | Phase 2: Zero-storage rule-based and AI-powered detection | MVP | PRD-005; optional PRD-007 AI | Gurkanwal | Gurkanwal |
| PRD-006 | [`PRD-006-cybersecurity-knowledge-base-management.md`](./PRD-006-cybersecurity-knowledge-base-management.md) | Cybersecurity Knowledge Base Management | 4 | Phase 2: Zero-storage rule-based and AI-powered detection | MVP | PRD-002 | Gurkanwal | Gurkanwal |
| PRD-007 | [`PRD-007-ai-email-detection.md`](./PRD-007-ai-email-detection.md) | AI Email Detection (AWS Bedrock and RAG) | 5 | Phase 2: Zero-storage rule-based and AI-powered detection | MVP | PRD-005, PRD-006 | Gurkanwal | Gurkanwal |
| PRD-009 | [`PRD-009-phishing-detection-history.md`](./PRD-009-phishing-detection-history.md) | Phishing Detection History (Metadata-Only) | 6 | Phase 2: Zero-storage rule-based and AI-powered detection | MVP | PRD-005, PRD-008 | Gurkanwal | Gurkanwal |
| PRD-010 | [`PRD-010-cybersecurity-learning-centre.md`](./PRD-010-cybersecurity-learning-centre.md) | Cybersecurity Learning Centre | 7 | Phase 3: Learning, training, and AI-powered cybersecurity assistance | MVP | PRD-002 | Gurkanwal | Gurkanwal |
| PRD-011 | [`PRD-011-cybersecurity-awareness-quizzes.md`](./PRD-011-cybersecurity-awareness-quizzes.md) | Cybersecurity Awareness Quizzes | 8 | Phase 3: Learning, training, and AI-powered cybersecurity assistance | MVP | PRD-010 | Gurkanwal | Gurkanwal |
| PRD-013 | [`PRD-013-ai-cybersecurity-assistant.md`](./PRD-013-ai-cybersecurity-assistant.md) | AI Cybersecurity Assistant | 9 | Phase 3: Learning, training, and AI-powered cybersecurity assistance | MVP | PRD-002, PRD-006, PRD-007 | Gurkanwal | Gurkanwal |
| PRD-014 | [`PRD-014-personal-cybersecurity-dashboard.md`](./PRD-014-personal-cybersecurity-dashboard.md) | Personal Cybersecurity Dashboard | 10 | Phase 4: User and admin visibility of activity and feedback | MVP | PRD-009; optional PRD-010, PRD-011, PRD-012 | Gurkanwal | Gurkanwal |
| PRD-012 | [`PRD-012-interactive-phishing-awareness-training.md`](./PRD-012-interactive-phishing-awareness-training.md) | Interactive Phishing Awareness Training | 11 | Phase 3: Learning, training, and AI-powered cybersecurity assistance | MVP | PRD-010 | Gurkanwal | Gurkanwal |
| PRD-016 | [`PRD-016-phishing-detection-feedback.md`](./PRD-016-phishing-detection-feedback.md) | Phishing Detection Feedback | 12 | Phase 4: User and admin visibility of activity and feedback | MVP | PRD-005, PRD-009 | Gurkanwal | Gurkanwal |
| PRD-019 | [`PRD-019-security-audit-logs.md`](./PRD-019-security-audit-logs.md) | Security Audit Logs | 13 | Phase 6: Security, auditing, and privacy | MVP | PRD-002 | Gurkanwal | Gurkanwal |
| PRD-020 | [`PRD-020-user-data-and-privacy-management.md`](./PRD-020-user-data-and-privacy-management.md) | User Data and Privacy Management | 14 | Phase 6: Security, auditing, and privacy | MVP | PRD-002, PRD-009 | Gurkanwal | Gurkanwal |

### Nice to have — build only if time allows

| PRD | File | Title | Build order | Phase | Release | Dependencies | Owner | Reviewer |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| PRD-004 | [`PRD-004-administrator-user-management.md`](./PRD-004-administrator-user-management.md) | Administrator User Management | 15 | Phase 1: Secure access for users and administrators | Later | PRD-002 | Gurkanwal | Gurkanwal |
| PRD-017 | [`PRD-017-phishing-detection-review-management.md`](./PRD-017-phishing-detection-review-management.md) | Phishing Detection Review Management | 16 | Phase 5: Administration and review | Later | PRD-004, PRD-016 | Gurkanwal | Gurkanwal |
| PRD-015 | [`PRD-015-administrator-analytics-dashboard.md`](./PRD-015-administrator-analytics-dashboard.md) | Administrator Analytics Dashboard | 17 | Phase 4: User and admin visibility of activity and feedback | Later | PRD-002, PRD-009 | Gurkanwal | Gurkanwal |
| PRD-018 | [`PRD-018-report-generation-and-export.md`](./PRD-018-report-generation-and-export.md) | Report Generation and Export | 18 | Phase 5: Administration and review | Later | PRD-015 | Gurkanwal | Gurkanwal |
| PRD-003 | [`PRD-003-user-profile-management.md`](./PRD-003-user-profile-management.md) | User Profile Management | 19 | Phase 1: Secure access for users and administrators | Later | PRD-002 | Gurkanwal | Gurkanwal |

## Usage with OpenSpec
1. The PRD archive is `docs/prds.zip`; the Markdown files live in `docs/prds/`.
2. Check the project with `openspec list`, then create a focused change with `openspec new change <change-name>`.
3. Review the change plan with `openspec status --change <change-name>` and `openspec show <change-name>`.
4. After the change is agreed, implement it and check it with `openspec validate <change-name>`.
5. Archive a completed change with `openspec archive <change-name>`.

## Indicator Catalogue

Rules-based and AI-assisted detection use the same stable warning-sign names. Keep these names consistent in scan results, learning links, feedback, and reports.

| Stable name | Meaning |
| :--- | :--- |
| `LOOKALIKE_DOMAIN` | A domain imitates a trusted organization or service. |
| `URGENCY_LANGUAGE` | The message pressures the reader to act quickly. |
| `THREAT_LANGUAGE` | The message threatens a loss, penalty, or account restriction. |
| `CREDENTIAL_REQUEST` | The message asks for a password, sign-in code, or other secret. |
| `PAYMENT_REQUEST` | The message requests money or payment details. |
| `SENDER_ADDRESS_MISMATCH` | The sender address does not fit the claimed sender. |
| `DISPLAY_NAME_DOMAIN_MISMATCH` | The sender's display name and address domain do not match. |
| `REPLY_TO_MISMATCH` | The reply address differs suspiciously from the sender address. |
| `BRAND_IMPERSONATION` | The message imitates a known organization or brand. |
| `DISGUISED_LINK` | The visible link text hides a different destination. |
| `SHORTENED_URL` | A shortened link hides its destination. |
| `RAW_IP_ADDRESS` | A link uses a numeric network address instead of a familiar domain. |
| `HIGH_RISK_DOMAIN_SUFFIX` | A domain uses a suffix commonly associated with abuse. |
| `EXCESSIVE_SUBDOMAINS` | A domain has an unusually long chain of subdomains. |
| `URL_AT_OBFUSCATION` | An address uses an at-sign to obscure its apparent destination. |
| `MISSING_HTTPS` | A link lacks the expected secure connection indicator. |
| `UNEXPECTED_ATTACHMENT` | The message includes an unexpected or suspicious attachment. |
| `UNUSUAL_REQUEST` | The message asks for an unexpected or out-of-pattern action. |

PRD-005, PRD-007, and PRD-008 must use these names consistently. PRD-010 uses the same names to connect warning signs with lessons.
