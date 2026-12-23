# Proposal

## Why

Users need a quick, explainable first opinion when an email looks suspicious. This prototype adds deterministic rule checks that score common phishing indicators, explain the findings, and retain the submitted email with its result so the user can review it later.

## What Changes

- Add a signed-in React page to paste email text and review its score, verdict, and matched reasons.
- Add a FastAPI rule-check endpoint for urgent wording, credential/payment requests, mismatched link text and URL, lookalike sender domains, and shortened URLs.
- Assign a deterministic 0–100 score with PRD-005 labels: Low risk (0–29), Medium risk (30–69), and High risk (70–100).
- Save the original submitted email text (up to 20,000 characters), owner, timestamp, score, risk level, and matched reasons in PostgreSQL.
- Add an owner-scoped history response that returns only a preview of the stored email's first 200 characters, never the full email text.
- Never write submitted email text to application, access, or error logs.
- Refuse empty and over-20,000-character submissions, never follow submitted links, and clearly state that automated results may be wrong.

## Capabilities

### New Capabilities
- `email-phishing-detection`: Signed-in users can submit email text for deterministic phishing checks, receive an explainable scored verdict, and retrieve only their own saved results with short email previews.

### Modified Capabilities
- None.

## Impact

- React: add an email-check flow reachable from the authenticated dashboard.
- FastAPI: add an authenticated detection endpoint and deterministic rule/scoring logic.
- PostgreSQL: add a result table containing the bounded email text and its owner, timestamp, score, risk level, and reasons; history responses expose only a 200-character preview.
- Dependencies: reuse the existing React/Vite, FastAPI, SQLAlchemy, PostgreSQL, and pytest stack; no AI service is required for this prototype.