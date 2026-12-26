# Proposal

## Why

Users need a quick, explainable first opinion when an email looks suspicious. This prototype adds deterministic rule checks that score common phishing indicators, explain the findings, and retain only non-sensitive result metadata so the user can review scan outcomes later.

## What Changes

- Add a signed-in React page to paste email text and review its score, verdict, and matched reasons.
- Add a FastAPI rule-check endpoint for urgent wording, credential/payment requests, mismatched link text and URL, lookalike sender domains, and shortened URLs.
- Assign a deterministic 0–100 score with PRD-005 labels: Low risk (0–29), Medium risk (30–69), and High risk (70–100).
- Save only non-sensitive result metadata (owner, timestamp, input type, score, risk level, matched indicator names, and result source) in PostgreSQL.
- Add an owner-scoped history response containing result metadata only; never retain or return submitted email content, addresses, or links.
- Never retain submitted email text, sender or reply-to addresses, subject, or links in records or application, access, or error logs.
- Refuse empty and over-20,000-character submissions, never follow submitted links, and clearly state that automated results may be wrong.

## Capabilities

### New Capabilities
- `email-phishing-detection`: Signed-in users can submit email text for deterministic phishing checks, receive an explainable scored verdict, and retrieve only their own saved non-sensitive result metadata.

### Modified Capabilities
- None.

## Impact

- React: add an email-check flow reachable from the authenticated dashboard.
- FastAPI: add an authenticated detection endpoint and deterministic rule/scoring logic.
- PostgreSQL: add a result table containing only the owner's ID, timestamp, input type, score, risk level, warning-sign names, and result source. Submitted email content and its addresses and links are never stored.
- Dependencies: reuse the existing React/Vite, FastAPI, SQLAlchemy, PostgreSQL, and pytest stack; no AI service is required for this prototype.