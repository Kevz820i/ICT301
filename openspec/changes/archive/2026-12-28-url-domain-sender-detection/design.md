# Design

## Context

See proposal.md and specs/url-domain-sender-detection/spec.md for motivation and behavior. PRD-005 already provides local URL parsing, domain normalization, brand look-alike checks, disguised/shortened-link checks, a 0–100 score with Low/Medium/High bands, and the `EmailDetectionResult` metadata record. Its current detector does not yet handle structured sender/display-name or reply-to mismatches. The authenticated API and dashboard already use cookie sessions, CSRF protection, and React text rendering. No PRD-007 AI integration exists in the backend.

## Goals / Non-Goals

**Goals:**
- Keep one shared rule implementation for email and URL/domain/sender checks, including the sender mismatch rules completed for this capability.
- Preserve deterministic scoring and the existing result model, ownership, and metadata-only persistence.
- Keep all parsing local and make submitted values inert through validation, analysis, and display.

**Non-Goals:**
- AI calls, URL expansion, DNS/reputation checks, page loading, redirects, or external scanning services.
- A new result table, retention of scan inputs, bulk scanning, or a learning-centre implementation.

## Decisions

1. **Extend the PRD-005 rule module instead of creating a second detector.** Refactor the shared parsing/matching boundary only as needed to accept typed URL, domain, and sender fields. Reuse the existing brand list, URL normalization, link, and scoring logic. Add `SENDER_ADDRESS_MISMATCH`, `DISPLAY_NAME_DOMAIN_MISMATCH`, and `REPLY_TO_MISMATCH` once in that shared module because the PRD-005 implementation does not currently provide them; call the same rules for this feature. A separate PRD-008 detector would drift from email checks.

2. **Use an explicit typed request.** Represent a check as `url`, `domain`, or `sender`; URL/domain requests contain one value, while sender requests contain an address and optional display name/reply-to. Enforce a 2,000-character total across supplied fields. Reject malformed values instead of guessing their type. This avoids accepting ordinary prose or phone numbers as scan targets.

3. **Sanitize and parse locally.** Remove active markup before validation, then use standard-library parsing and IDNA normalization for hosts and email addresses. Detect IP literals, suspicious suffixes, excessive subdomains, user-info obfuscation, insecure schemes, known shorteners, and configured brand look-alikes from the submitted string only. A shortener is reported as `SHORTENED_URL`; do not resolve it. Avoid a new dependency or any DNS/HTTP client.

4. **Use only catalogue identifiers and shared risk bands.** Findings use the exact Indicator Catalogue names. Reuse PRD-005's scoring structure and 0–29/30–69/70–100 bands, with fixed weights for the new URL/domain/sender categories in the shared rule configuration. Treat the score as a prototype risk indicator, not a probability. When no AI service is available, return the unmodified rule result; a medium result remains medium.

5. **Reuse `EmailDetectionResult` with bounded PRD-009 metadata.** Persist owner, timestamp, input type (`url`, `domain`, or `sender`), score/risk, warning-sign names, result source, address preview, findings/advice/sources, and ai_completed. Address preview is domain plus path, with query/fragment removed and path text bounded. Do not persist full URLs or sender details. See [docs/constitution-notes.md](/Users/gurkanwalsingh/Desktop/AI_PHISHING/ICT301/docs/constitution-notes.md).

6. **Keep the new screen behind existing session checks.** Add a dashboard entry and a signed-in page with a type-specific form. Render the inspected value and highlighted pieces as React text nodes, never anchors or HTML. Add Learn more links to unread/read published PRD-010 lessons using the shared warning-sign → lesson-tag mapping; return no link when no match exists.

## Risks / Trade-offs

- [Local rules miss novel attacks and can flag legitimate domains] -> Keep dictionaries and thresholds explicit, deterministic, and covered by positive/negative tests; explain that results are guidance.
- [No DNS or destination access means reputation and redirect targets are unknown] -> State that shortened URLs are not expanded and recommend verifying through a trusted channel.
- [Reusing a table named for email checks is not an ideal long-term name] -> Keep the current schema unchanged as requested; revisit table naming only in a separately reviewed migration.
- [Active-content removal can alter pasted formatting] -> Validate the sanitized value and return a clear error when it no longer contains a supported check target.

## Migration Plan

No database migration is needed. Deploy the shared rule/API changes and frontend route alongside the existing PRD-005 table. Roll back the URL/domain/sender route and page while leaving email scanning and existing result records intact.
