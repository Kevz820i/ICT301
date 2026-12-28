# Tasks

## 1. Detection-result metadata migration

- [x] 1.1 Additive migration `0011_detection_history_metadata` with `down_revision = "0010_cybersecurity_quizzes"` (confirmed by `alembic heads`); extend `email_detection_results` with 80-character subject, sender-address-only, 200-character domain/path address previews, findings/advice/sources, and `ai_completed`, plus exactly `(user_id, created_at)`, `(user_id, risk_level, created_at)`, and `(user_id, input_type, created_at)` indexes; verify migration, model parity, and exactly one Alembic head with focused migration tests.
- [x] 1.2 Update PRD-005 and PRD-008 result creation to save sender address without display name, subject cut to 80 characters, URL domain plus path cut to 80 characters with query/fragment removed, rule findings/advice/sources, and `ai_completed=false`; verify the evil.example URL example and that no email body/full URL/token/email query data is stored, and that 1,000-result owner queries use the indexed projection.
- [x] 1.3 Update [docs/constitution-notes.md](../../../../docs/constitution-notes.md) with a short bounded-preview privacy section stating that subject/sender/address previews are the only personal text stored for history, why this is used, and that PRD-020 will handle deletion and retention; verify the section exists and contains no raw-body/full-URL storage allowance.

## 2. History list/search API

- [x] 2.1 Add signed-in `GET /history` with newest-first 20-row paging, combined `q/type/risk/from/to` filters, Australia/Sydney whole-day dates, and URL-safe validation; verify 422 values/ranges, newest ordering, High + last-30-days, subject/sender/address search, combined filters, 20-row pagination, past-end totals, `(no preview)` fallback, and no email-body leakage with pytest.

## 3. Owner-safe history detail

- [x] 3.1 Add signed-in `GET /history/{id}` using owner+ID lookup and identical 404 behavior for missing/foreign results; verify rule findings/advice/sources/AI false status, older empty-findings fallback, and that another user's ID cannot be distinguished from a missing ID with pytest.

## 4. My History frontend

- [x] 4.1 Add `/history` and `/history/{id}` routes, dashboard entry and signed-in "My history" navigation link, URL-backed search/type/risk/date/page controls, Clear filters, pagination, brand-new and no-match empty states, and inert plain-text address/link rendering; verify filters, paging URL state, empty states, detail navigation, and non-clickable addresses with Vitest.
