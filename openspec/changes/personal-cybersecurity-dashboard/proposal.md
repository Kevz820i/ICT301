# Proposal

## Why

Signed-in users need a private at-a-glance view of phishing exposure and existing learning progress after sign-in. The dashboard should reuse PRD-009 history, PRD-010 lessons, PRD-011 quizzes, and PRD-021 two-step verification without adding another data store.

## What Changes

- Add signed-in `GET /dashboard` for personal totals, Sydney-calendar 3-month risk counts, five recent checks, training summaries, a deterministic suggested next step, and a new-user flag.
- Reuse `email_detection_results`, `lesson_reads`, `quiz_attempts`, and `users.totp_enabled`; add no new database table or migration.
- Use current-user-only queries and efficient aggregate queries for under-2-second loading with 1,000 checks.
- Extend the existing React `DashboardPage` with summary tiles, plain HTML/CSS or SVG risk chart plus text table, recent-check links, suggested-next-step card, and a friendly new-user state.
- Define average quiz score using the user's best attempt for each quiz, as a percentage; hide training tiles when the corresponding activity is absent.
- Define deterministic suggested-next-step precedence: 2FA off, unread published lesson matching recent High-risk warning tags, category with no quiz attempt, otherwise check an email.
- Add backend and Vitest acceptance coverage for privacy, ownership, Sydney month boundaries, training, and suggestion ordering.

This change does not add cross-user comparisons, export/printing, PRD-015 admin data, telemetry, exercises, or AI suggestions.

## Capabilities

### New Capabilities

- `personal-cybersecurity-dashboard`: Owner-only personal dashboard totals, trend chart data, recent checks, training summaries, deterministic next-step suggestions, and new-user onboarding.

### Modified Capabilities

None.

## Impact

- FastAPI read-only dashboard endpoint.
- Reuse of existing detection, lesson-read, quiz-attempt, and TOTP tables/fields.
- No migration or new database table.
- Extensions to [frontend/src/DashboardPage.jsx](/Users/gurkanwalsingh/Desktop/AI_PHISHING/ICT301/frontend/src/DashboardPage.jsx) and shared dashboard styles/tests.
- No external APIs, AWS, AI calls, chart library, or PRD-012 exercise metrics.
