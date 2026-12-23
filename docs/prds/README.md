# Product Requirements Documents (PRDs) — GitHub Spec Kit Ready

**Project:** AI-Driven Phishing Detection and Cybersecurity Awareness Platform  
**Version:** 3.0 (Architecture-Aligned Edition)  
**Date:** 15 December 2026  
**Structure:** 20 Vertical-Slice PRDs across 6 Phase Deliverables (10-Feature MVP + 10 Later PRDs)

## Key Architectural Decisions Embedded Across All PRDs
1. **Ephemeral Zero-Storage Processing:** Submitted emails, URLs, bare domains, and sender addresses are processed strictly in volatile memory and discarded immediately after analysis completes. Raw submissions are never persisted to PostgreSQL, Amazon S3, or logs.
2. **Plain-Text Sanitisation and Defanging:** Active HTML/scripts are stripped and URLs are converted to inert plain text prior to scanning or rendering. Submitted links are never visited, fetched, or clickable.
3. **Five-Table MVP PostgreSQL Relational Schema:** Core MVP persistence uses strictly five relations: `USERS`, `SCAN_METADATA`, `LESSONS`, `KNOWLEDGE_DOCUMENTS`, and `SECURITY_AUDIT_LOGS`. Post-MVP tables (quizzes, interactive training, feedback) are explicitly marked as deferred migrations.
4. **Two-Stage Pre-Filter Pipeline:** Stage 1 resolves negligible and clear-cut inputs locally to conserve Amazon Bedrock tokens; Stage 2 escalates ambiguous inputs to Bedrock RAG.

## Master PRD Index

| PRD | File | Phase | Release | Dependencies | Owner | Reviewer |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| PRD-001 | [`PRD-001-user-registration.md`](./PRD-001-user-registration.md) | Phase 1: Secure access for users and administrators | MVP | None | TBC | TBC |
| PRD-002 | [`PRD-002-user-login-and-logout.md`](./PRD-002-user-login-and-logout.md) | Phase 1: Secure access for users and administrators | MVP | PRD-001 | TBC | TBC |
| PRD-003 | [`PRD-003-user-profile-management.md`](./PRD-003-user-profile-management.md) | Phase 1: Secure access for users and administrators | Later | PRD-002 | TBC | TBC |
| PRD-004 | [`PRD-004-administrator-user-management.md`](./PRD-004-administrator-user-management.md) | Phase 1: Secure access for users and administrators | MVP | PRD-002 | TBC | TBC |
| PRD-005 | [`PRD-005-rule-based-email-phishing-detection.md`](./PRD-005-rule-based-email-phishing-detection.md) | Phase 2: Zero-storage rule-based and AI-powered detection | MVP | PRD-002 | TBC | TBC |
| PRD-006 | [`PRD-006-cybersecurity-knowledge-base-management.md`](./PRD-006-cybersecurity-knowledge-base-management.md) | Phase 2: Zero-storage rule-based and AI-powered detection | MVP | PRD-004 | TBC | TBC |
| PRD-007 | [`PRD-007-ai-email-detection.md`](./PRD-007-ai-email-detection.md) | Phase 2: Zero-storage rule-based and AI-powered detection | MVP | PRD-005, PRD-006 | TBC | TBC |
| PRD-008 | [`PRD-008-suspicious-url-domain-sender-detection.md`](./PRD-008-suspicious-url-domain-sender-detection.md) | Phase 2: Zero-storage rule-based and AI-powered detection | MVP | PRD-007 | TBC | TBC |
| PRD-009 | [`PRD-009-phishing-detection-history.md`](./PRD-009-phishing-detection-history.md) | Phase 2: Zero-storage rule-based and AI-powered detection | MVP | PRD-007, PRD-008 | TBC | TBC |
| PRD-010 | [`PRD-010-cybersecurity-learning-centre.md`](./PRD-010-cybersecurity-learning-centre.md) | Phase 3: Learning, training, and AI-powered cybersecurity assistance | MVP | PRD-004 | TBC | TBC |
| PRD-011 | [`PRD-011-cybersecurity-awareness-quizzes.md`](./PRD-011-cybersecurity-awareness-quizzes.md) | Phase 3: Learning, training, and AI-powered cybersecurity assistance | Later | PRD-010 | TBC | TBC |
| PRD-012 | [`PRD-012-interactive-phishing-awareness-training.md`](./PRD-012-interactive-phishing-awareness-training.md) | Phase 3: Learning, training, and AI-powered cybersecurity assistance | Later | PRD-010 | TBC | TBC |
| PRD-013 | [`PRD-013-ai-cybersecurity-assistant.md`](./PRD-013-ai-cybersecurity-assistant.md) | Phase 3: Learning, training, and AI-powered cybersecurity assistance | Later | PRD-002, PRD-006 | TBC | TBC |
| PRD-014 | [`PRD-014-personal-cybersecurity-dashboard.md`](./PRD-014-personal-cybersecurity-dashboard.md) | Phase 4: User and admin visibility of activity and feedback | Later | PRD-009 | TBC | TBC |
| PRD-015 | [`PRD-015-administrator-analytics-dashboard.md`](./PRD-015-administrator-analytics-dashboard.md) | Phase 4: User and admin visibility of activity and feedback | MVP | PRD-004, PRD-009 | TBC | TBC |
| PRD-016 | [`PRD-016-phishing-detection-feedback.md`](./PRD-016-phishing-detection-feedback.md) | Phase 4: User and admin visibility of activity and feedback | Later | PRD-009 | TBC | TBC |
| PRD-017 | [`PRD-017-phishing-detection-review-management.md`](./PRD-017-phishing-detection-review-management.md) | Phase 5: Administration and review | Later | PRD-004, PRD-016 | TBC | TBC |
| PRD-018 | [`PRD-018-report-generation-and-export.md`](./PRD-018-report-generation-and-export.md) | Phase 5: Administration and review | Later | PRD-015 | TBC | TBC |
| PRD-019 | [`PRD-019-security-audit-logs.md`](./PRD-019-security-audit-logs.md) | Phase 6: Security, auditing, and privacy | Later | PRD-004 | TBC | TBC |
| PRD-020 | [`PRD-020-user-data-and-privacy-management.md`](./PRD-020-user-data-and-privacy-management.md) | Phase 6: Security, auditing, and privacy | Later | PRD-003, PRD-009 | TBC | TBC |

## Usage with GitHub Spec Kit
1. Extract this archive into the root of your repository so files land under `docs/prds/`.
2. Run `/speckit-constitution` first to lock in the shared Docker, React, FastAPI, PostgreSQL (5-table), and AWS Bedrock RAG standards.
3. Start with `/speckit-specify Read docs/prds/PRD-001-user-registration.md and specify registration only.`
