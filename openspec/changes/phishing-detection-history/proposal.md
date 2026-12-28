# Proposal

## Why

Users need to revisit prior phishing checks and recognise recurring warning patterns while the application continues to follow strict zero-storage rules. PRD-005 already records owner-scoped detection metadata, so history should reuse that table instead of creating a second result store.

## What Changes

- Add a paginated, owner-scoped My History API at `GET /history` with 20 records per page, newest first.
- Add combined search and filters for short subject/sender/address preview, input type, risk level, and date range.
- Add `GET /history/{id}` for full saved result details, with identical 404 responses for missing and foreign-owned records.
- Extend the existing `email_detection_results` table rather than creating a second results table:
  - bounded preview/search fields
  - saved findings/explanation data
  - advice and sources metadata
  - AI-completion status
- Link previews contain only domain plus a path cut to 80 characters, with query strings and fragments removed.
- Subject previews are cut to 80 characters; sender previews contain the sender address only.
- Add owner/time and filter indexes for fast history queries.
- Add authenticated React My History and detail pages with URL-preserved filters/paging, empty states, clear-filters action, My history navigation, and inert plain-text addresses/links.
- Add focused pytest and Vitest coverage for ownership, filtering, search, pagination, privacy, and empty states.

This change does not add deletion, export, charts, re-running checks, or AI calls.

## Capabilities

### New Capabilities

- `phishing-detection-history`: Private metadata-only paginated history, combined search/filtering, owner-safe detail lookup, and an accessible React history experience.

### Modified Capabilities

None.

## Impact

- Additive Alembic migration for existing detection-result metadata and indexes.
- FastAPI history routes using existing signed-in-user dependencies.
- Existing PRD-005 email and PRD-008 URL/domain/sender result creation must populate safe preview and saved-detail fields.
- React routes/pages for `/history` and `/history/{id}` plus dashboard navigation.
- No raw email body or full submitted URL is stored or returned; no external APIs or AWS are used.
