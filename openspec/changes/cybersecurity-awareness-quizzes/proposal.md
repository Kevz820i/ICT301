# Proposal

## Why

Cybersecurity users need active recall after reading Learning Centre lessons. Topic-specific quizzes can reinforce phishing recognition, provide immediate constructive explanations, and preserve private attempt history without introducing AI or external services.

## What Changes

- Add quizzes, ordered quiz questions, answer options, quiz attempts, and attempt-answer snapshots in PostgreSQL with Alembic migrations.
- Add signed-in APIs to list published quizzes with category and question count, show quiz payloads without answer keys, submit and score answers, and list the current user's attempts.
- Add administrator-only quiz create/edit/preview/publish/unpublish APIs that reuse current auth, CSRF, and role-check conventions.
- Preserve each submitted question text, option text, correct answer, explanation, and lesson link in the attempt snapshot so later quiz edits cannot change historical scores or reviews.
- Make snapshot attempt records deletion-safe: deleting or replacing questions/options and unlinked lessons will not delete or block saved attempts.
- Expose a snapshot-only attempt review endpoint by attempt ID, owner-restricted and usable after page refresh.
- Add stable quiz slugs and fixed question/option display order.
- Compare and display best/latest score as percentages while retaining count and percentage text.
- Add a one-question-at-a-time React quiz runner, category/question-count quiz directory, encouraging results review, and administrator quiz editor.
- Add a local idempotent seed for two five-question starter quizzes in existing lesson categories.
- Add focused pytest and Vitest coverage for concealment, scoring, attempt history, publication, administrator refusal, snapshot integrity, and accessible quiz interactions.

This change does not add analytics dashboards, timers, certificates, leaderboards, AI-generated questions, or interactive mock-email exercises.

## Capabilities

### New Capabilities

- `cybersecurity-awareness-quizzes`: Published quiz browsing, concealed quiz execution, server-side scoring, private attempt history, immutable attempt snapshots, and administrator quiz publishing.

### Modified Capabilities

None.

## Impact

- New SQLAlchemy models and an Alembic migration in the existing FastAPI/PostgreSQL backend.
- New user and administrator quiz route modules, Pydantic payload validation, and CSRF/auth dependencies.
- React quiz directory, runner, results, and administrator editor routes.
- Local seed script and focused pytest/Vitest coverage.
- No external network services, AWS resources, or AI calls.
