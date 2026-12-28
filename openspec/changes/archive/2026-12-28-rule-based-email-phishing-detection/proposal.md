# Proposal

## Why

Users need a quick, explainable first opinion when an email looks suspicious. This prototype adds deterministic rule checks that score common phishing indicators, explain the findings, and retain only non-sensitive result metadata so the user can review scan outcomes later.

## What Changes

- Add a signed-in React page to paste email text and review its score, verdict, and matched reasons.
- Add a FastAPI rule-check endpoint for urgent wording, credential/payment requests, mismatched link text and URL, lookalike sender domains, and shortened URLs.
- Assign a deterministic 0–100 score with PRD-005 labels: Low risk (0–29), Medium risk (30–69), and High risk (70–100).
- Save owner, timestamp, input type, score, risk level, matched indicator names, result source, bounded subject/sender previews, findings/advice/sources, and ai_completed in PostgreSQL.
- Subject preview is 80 characters; sender preview is the sender address without display name. Raw email text, reply-to, full submitted sender fields, and links are never retained or returned.
- `/detection/email-checks` remains as a compatibility endpoint, but `/history` is the main owner-scoped history API.
- Follow the bounded-preview rule documented in [docs/constitution-notes.md](/Users/gurkanwalsingh/Desktop/AI_PHISHING/ICT301/docs/constitution-notes.md).
- Refuse empty and over-20,000-character submissions, never follow submitted links, and clearly state that automated results may be wrong.

## Capabilities

### New Capabilities
- `email-phishing-detection`: Signed-in users can submit email text for deterministic phishing checks, receive an explainable scored verdict, and retrieve only their own saved non-sensitive result metadata.

### Modified Capabilities
- None.

## Impact

- React: add an email-check flow reachable from the authenticated dashboard.
- FastAPI: add an authenticated detection endpoint and deterministic rule/scoring logic.
- PostgreSQL: reuse `email_detection_results` and its bounded PRD-009 history fields; email body and full URLs are never stored.
- Dependencies: reuse the existing React/Vite, FastAPI, SQLAlchemy, PostgreSQL, and pytest stack; no AI service is required for this prototype.