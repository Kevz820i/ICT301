# Design

## Context

See proposal.md for motivation and specs/email-phishing-detection/spec.md for the behavior contract. The project already has authenticated FastAPI routes, SQLAlchemy models, Alembic migrations, a React dashboard, and PostgreSQL. The requested PRD Markdown path is absent; the requirements were read from PRD-005 in the root combined PRD.docx.

## Goals / Non-Goals

**Goals:**
- Reuse the existing authenticated-user dependency and local React/PostgreSQL stack.
- Keep scoring deterministic, explainable, bounded, and independent of network services.
- Persist only non-sensitive scan metadata while keeping ownership and operational history appropriately constrained; discard submitted content after producing the result.

**Non-Goals:**
- AI analysis, attachment scanning, mailbox integration, feedback, or administrator-editable rules.
- Verifying that a sender or destination is legitimate by contacting a DNS, web, or reputation service.

## Decisions

1. **Keep the rule engine local and deterministic.** Implement rules as pure functions over submitted text, with normalized input and a fixed ordered result list. Use Python's standard email/text and HTML parsing utilities; never fetch URLs, resolve redirect targets, render submitted HTML, or execute content. Parse available `From:` headers, HTML anchors, Markdown links, and raw URLs from the pasted text. This avoids an external scanning dependency and gives identical results for identical input and rule version.

2. **Use fixed prototype weights and category-level matches.** Count each signal category at most once per submission: urgency 15, credential request 35, payment request 30, link-text mismatch 30, lookalike sender domain 35, and shortened URL 20 points. Sum and cap at 100; map 0–29 to Low, 30–69 to Medium, and 70–100 to High. Return a stable reason identifier and plain-language explanation for each category. These starter weights are prototype assumptions to validate against a small synthetic/public test set; they are not a calibrated probability of fraud.

3. **Use small, explicit dictionaries for the first prototype.** Keep urgency phrases, credential/payment terms, known shortener domains, and brand domains in version-controlled rule configuration. Normalize domains with IDNA before comparison; flag only a configured lookalike match using a documented string-distance threshold. A curated list and conservative matching are preferable to an opaque external service, but will miss new brands and may produce false positives.

4. **Persist bounded PRD-009 result metadata.** Reuse `email_detection_results` for the generated ID, owner, timestamp, input type, score/risk, warning-sign names, result source, subject/sender bounded previews, findings, advice, sources, and ai_completed. Subject preview is capped at 80 characters and sender preview contains the sender address without display name. The authenticated `POST /detection/email-check` handler discards raw email text and never stores the body, reply-to, or full links. See [docs/constitution-notes.md](/Users/gurkanwalsingh/Desktop/AI_PHISHING/ICT301/docs/constitution-notes.md).

5. **Expose owner-scoped history.** `/history` is the main PRD-009 API. `GET /detection/email-checks` remains a compatibility endpoint for existing clients and frontend code, but returns only saved metadata and bounded previews; it does not expose raw email content or full links.

6. **Keep submitted content out of logs.** Do not log request bodies, rule input, or submitted text in application/access logs. Validation and exception messages must describe the field/limit without embedding its value. Test log output with a unique marker in submitted email text and assert that the marker is absent.

7. **Keep the React view plain-text and reviewable.** Add an authenticated check page reachable from the dashboard. Submit the textarea value as JSON, show the score, risk label, reasons, general advice, and automated-check disclaimer. Render reasons and result metadata as text, never as HTML. Remind users to paste only the relevant email content.

## Risks / Trade-offs

- [Keyword rules miss novel wording and can flag benign messages] -> State that results are automated and may be wrong, list exact matched reasons, and treat weights as tunable prototype values.
- [Lookalike detection depends on a small brand list and string distance] -> Keep the list and threshold explicit and covered by tests; do not present a match as proof of impersonation.
- [URL parsing may misread unusual pasted formatting] -> Support the documented HTML-anchor, Markdown-link, and raw-URL forms; add parser tests and never follow a parsed link.
- [Scan metadata may still reveal user activity] -> Restrict row access to the owner and apply the eventual PRD-020 metadata-retention policy before production use; never persist submitted content.

## Migration Plan

1. Add an additive Alembic migration creating the result table with metadata-only columns and an owner/creation-time index; no existing data needs backfill.
2. Deploy the API and React route after applying the migration. Roll back by removing the route/UI and, if no submitted emails must be retained, dropping only the new result table.

## Open Questions

- Confirm the result-metadata retention period when PRD-020 is implemented; submitted email content is never retained.