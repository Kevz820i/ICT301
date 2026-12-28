# Proposal

## Why

Users need to assess suspicious links, domains, and sender details without visiting a potentially harmful destination or retaining private information. A local, deterministic check provides explainable warning signs while preserving the zero-storage behavior established for PRD-005.

## What Changes

- Add an authenticated scan flow for a URL, bare domain, or sender details, with validation and a 2,000-character request limit.
- Reuse the PRD-005 rule engine and extend its shared implementation once for sender-address, display-name/domain, and reply-to mismatches; do not add a second detector.
- Reuse the existing detection-result model and store bounded PRD-009 metadata, including address preview, findings/advice/sources, and ai_completed; no full submitted URL or sender details.
- Process active content and submitted values as inert text. Never open URLs, fetch pages, follow redirects, perform DNS lookups, or render results as clickable links.
- Show the rule result when AI analysis is unavailable; an unresolved medium result remains medium and is never presented as low risk.
- Provide plain-language explanations and next-step advice. Add unread/read published PRD-010 lesson links using the shared warning-sign → lesson-tag mapping where a real lesson matches.

## Capabilities

### New Capabilities
- `url-domain-sender-detection`: Authenticated users can check URLs, domains, and sender details using local rules and review a plain-text result without retaining submitted values.

### Modified Capabilities
- None. The project has no published OpenSpec capabilities yet; the PRD-005 capability exists only in its active change. The shared rule implementation will be reused here without duplicating its behavior.

## Impact

- FastAPI: add typed validation and authenticated scan handling, reusing `EmailDetectionResult` and its existing metadata-only table.
- Shared rules: extend `backend/app/email_detection.py` once for PRD-008 URL/domain/sender inputs and the currently missing sender mismatch checks.
- React: add a signed-in URL/domain/sender check page reachable from the dashboard; render inspected values only as plain text and provide advice without creating a parallel learning centre.
- Tests: cover input validation, all warning-sign paths, metadata-only persistence, owner isolation, no network activity, and safe result rendering.
- No schema migration or external detection service is required. PRD-007 AI integration remains unavailable and is not implemented by this change.
