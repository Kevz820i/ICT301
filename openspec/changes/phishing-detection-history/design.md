# Design

## Context

See [proposal.md](./proposal.md) for motivation and [the capability spec](./specs/phishing-detection-history/spec.md) for behavior. The existing `EmailDetectionResult` table is already the owner-scoped result store used by PRD-005 and PRD-008, and it has an owner/created-time index. This change adds history behavior and limited additive metadata to that table; it does not create a second result table.

## Goals / Non-Goals

**Goals:**
- Reuse `email_detection_results` as the sole detection history table.
- Keep raw email body text and full submitted URLs out of persistence.
- Expose bounded subject/sender/address previews and saved result explanations/advice/sources.
- Provide owner-safe search, filtering, pagination, and detail lookup.
- Preserve existing FastAPI, SQLAlchemy, Alembic, React, auth, CSRF, and test conventions.

**Non-Goals:**
- Delete/export APIs, charts, result re-running, external reputation services, AI calls, or AWS.
- Storing raw email body text or full submitted URL strings.
- Cross-user history or administrator aggregate views.

## Decisions

### Existing-table migration

Add Alembic revision `0011_detection_history_metadata` with `down_revision = "0010_cybersecurity_quizzes"`; `alembic heads` currently reports that exact revision as the only head.

Extend `email_detection_results` with bounded metadata columns:

- `subject_preview: String(80) nullable`
- `sender_preview: String(254) nullable` (sender address only; no display name)
- `address_preview: String(200) nullable`
- `findings: JSON nullable` for warning-sign/explanation pairs
- `advice: String/Text nullable`
- `sources: JSON nullable`
- `ai_completed: Boolean default false, not null`

Email check creation stores a subject preview cut to 80 characters and a sender address preview with no display name. URL/domain/sender checks store only the domain plus a path cut to 80 characters. Remove URL query strings and fragments before preview creation, and cut the final address preview to 200 characters. Example: `https://evil.example/login?token=abc&email=a@b.com` stores `evil.example/login`.

New rule-based PRD-005/008 rows store findings as warning-sign/explanation pairs, plain-English advice, sources such as `"Rule-based check"`, and `ai_completed=false`. Existing rows receive `ai_completed=false` and nullable metadata defaults.

Search uses bounded previews only. The list projection never selects or returns email body fields, because no such fields exist.

### Indexes

Keep `(user_id, created_at)` and add:

- `(user_id, risk_level, created_at)`
- `(user_id, input_type, created_at)`

1,000-row owner histories remain owner/time-indexed and page responses are limited to 20.

Do not add a combined `(user_id, created_at, risk_level, input_type)` index.

### API shape

Use a dedicated `history` or `detection_history` FastAPI module:

- `GET /history?page=1&q=&type=&risk=&from=&to=`
- `GET /history/{id}`

List response:

- `items`
- `page`
- `page_size=20`
- `total`
- `total_pages`

Rows include id, created_at, input_type, risk_level, result_source, warning_signs, and the appropriate short preview.

Detail response includes score, type, date, source, warning signs/findings, advice, sources, AI-completed status. It also returns a short preview but no raw body or full URL.

Both list and detail enforce `get_current_user`. Query all owner-scoped rows with `user_id == current_user.id`. Detail uses owner ID and ID in the same predicate, then 404; never distinguish missing and foreign records.

Search uses case-insensitive matching against `subject_preview`, `sender_preview`, and `address_preview`. For PostgreSQL, `ILIKE`/lowered comparisons and indexes can be used; SQLite tests use equivalent semantics.

Date filters use ISO whole-calendar dates in `Australia/Sydney`. `from` starts at local midnight; `to` is inclusive through 23:59:59.999999 local time. Invalid enums/formats and `from > to` return 422.

### Frontend

Add `/history` and `/history/{id}` routes and dashboard entry. On `/history`, read `q`, `type`, `risk`, `from`, `to`, and `page` from `URLSearchParams`; changing controls updates the URL and fetches. Clear filters removes filter/search params and resets page.

The brand-new empty state is "You haven't checked anything yet" with buttons to `/email-check` and `/url-domain-sender-check`. No matches uses "No checks match these filters".

Add a "My history" link to signed-in navigation.

Addresses, sender values, and address/link previews render with normal text nodes. Do not create anchors or Markdown links.

### Migration and rollout

Apply the additive migration before routes. Existing rows remain valid with null previews/details and `ai_completed=false`. Existing PRD-005/008 result creation should populate new columns going forward.

Rollback removes only newly added history columns/indexes after removing routes/UI. Do not remove or rewrite existing `email_detection_results`.

## Risks / Trade-offs

- **[Preview metadata may still contain personal information]** → Store only bounded subject/sender/address previews and never raw body or full URL text.
- **[LIKE search may scan large histories]** → Owner/time filtering first, limited page size, filter indexes, and bounded previews.
- **[Existing rows lack detail metadata]** → Return "(no preview)" in the list and "No findings are available" in the detail.
- **[Foreign/missing ID distinction]** → Use a combined owner/ID query and identical 404 payload.
- **[User-supplied addresses may contain HTML]** → Return previews as inert strings and render React text nodes only.

## Migration Plan

Create Alembic revision `0011_detection_history_metadata` with `down_revision` set to the latest quiz migration `0010_cybersecurity_quizzes`.

Upgrade:
1. Add bounded preview/detail columns to `email_detection_results`.
2. Set `ai_completed=false` for existing and new-null rows.
3. Add `(user_id, risk_level, created_at)` and `(user_id, input_type, created_at)` indexes while retaining `(user_id, created_at)`.
Do not add another combined index.

Rollback:
1. Remove the new filter indexes.
2. Drop the additive history metadata columns.
3. Leave the existing `email_detection_results` table and PRD-005/008 result rows intact.
4. Remove history routes/UI only after migration rollback is complete.

## Open Questions

None. The plan uses bounded preview fields and never stores submitted email body or full URL text.
