# Design

## Context

See proposal.md for motivation and specs/email-phishing-detection/spec.md for the behavior contract. The project already has authenticated FastAPI routes, SQLAlchemy models, Alembic migrations, a React dashboard, and PostgreSQL. The requested PRD Markdown path is absent; the requirements were read from PRD-005 in the root combined PRD.docx.

## Goals / Non-Goals

**Goals:**
- Reuse the existing authenticated-user dependency and local React/PostgreSQL stack.
- Keep scoring deterministic, explainable, bounded, and independent of network services.
- Persist the original email with its result while keeping ownership, history previews, and logs appropriately constrained.

**Non-Goals:**
- AI analysis, attachment scanning, mailbox integration, feedback, or administrator-editable rules.
- Verifying that a sender or destination is legitimate by contacting a DNS, web, or reputation service.

## Decisions

1. **Keep the rule engine local and deterministic.** Implement rules as pure functions over submitted text, with normalized input and a fixed ordered result list. Use Python's standard email/text and HTML parsing utilities; never fetch URLs, resolve redirect targets, render submitted HTML, or execute content. Parse available `From:` headers, HTML anchors, Markdown links, and raw URLs from the pasted text. This avoids an external scanning dependency and gives identical results for identical input and rule version.

2. **Use fixed prototype weights and category-level matches.** Count each signal category at most once per submission: urgency 15, credential request 35, payment request 30, link-text mismatch 30, lookalike sender domain 35, and shortened URL 20 points. Sum and cap at 100; map 0–29 to Low, 30–69 to Medium, and 70–100 to High. Return a stable reason identifier and plain-language explanation for each category. These starter weights are prototype assumptions to validate against a small synthetic/public test set; they are not a calibrated probability of fraud.

3. **Use small, explicit dictionaries for the first prototype.** Keep urgency phrases, credential/payment terms, known shortener domains, and brand domains in version-controlled rule configuration. Normalize domains with IDNA before comparison; flag only a configured lookalike match using a documented string-distance threshold. A curated list and conservative matching are preferable to an opaque external service, but will miss new brands and may produce false positives.

4. **Persist original text with the result, but never in logs or responses.** Add `email_text VARCHAR(20000) NOT NULL` to the new `email_detection_results` table alongside the generated ID, user foreign key, creation timestamp, integer score, risk label, and JSON reasons. Since no detection table or migration exists yet, the initial Alembic migration creates the table with this bounded column; no backfill is needed. The authenticated `POST /detection/email-check` handler saves the text and returns result metadata/reasons without echoing the full text.

5. **Expose history through a minimal owner-scoped projection.** Add `GET /detection/email-checks` using the authenticated user's ID from the session. Select only result fields needed by the history view and compute `email_preview` from the first 200 characters in the database query; never serialize `email_text`. This supports the requested preview without exposing complete messages to the history UI or other users.

6. **Keep submitted content out of logs.** Do not log request bodies, rule input, or submitted text in application/access logs. Validation and exception messages must describe the field/limit without embedding its value. Test log output with a unique marker in submitted email text and assert that the marker is absent.

7. **Keep the React view plain-text and reviewable.** Add an authenticated check page reachable from the dashboard. Submit the textarea value as JSON, show the score, risk label, reasons, general advice, and automated-check disclaimer. Render reasons and the short history preview as text, never as HTML. Remind users to paste only the relevant email content.

## Risks / Trade-offs

- [Keyword rules miss novel wording and can flag benign messages] -> State that results are automated and may be wrong, list exact matched reasons, and treat weights as tunable prototype values.
- [Lookalike detection depends on a small brand list and string distance] -> Keep the list and threshold explicit and covered by tests; do not present a match as proof of impersonation.
- [URL parsing may misread unusual pasted formatting] -> Support the documented HTML-anchor, Markdown-link, and raw-URL forms; add parser tests and never follow a parsed link.
- [Persisted email contains sensitive personal information] -> Restrict row access to the owner, never include the full text in history responses or logs, and apply the eventual PRD-020 retention policy before production use.

## Migration Plan

1. Add an additive Alembic migration creating the result table, including `email_text VARCHAR(20000)`, and owner/creation-time index; no existing data needs backfill.
2. Deploy the API and React route after applying the migration. Roll back by removing the route/UI and, if no submitted emails must be retained, dropping only the new result table.

## Open Questions

- Confirm the result-retention period when PRD-020 is implemented; until then, the prototype retains original email text with its result and exposes only the first 200 characters in history.