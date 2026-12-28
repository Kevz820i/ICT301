# Design

## Context

See [proposal.md](./proposal.md) for motivation and [the capability spec](./specs/cybersecurity-awareness-quizzes/spec.md) for requirements. The repository uses FastAPI, SQLAlchemy, PostgreSQL, Alembic, React/Vite, pytest, and Vitest. PRD-010 already provides lesson categories, lessons, signed-in routing, existing CSRF handling, and explicit administrator-role checks.

The quizzes feature must reuse those category and lesson records rather than duplicate category or lesson data. It must not use AWS, external APIs, or AI calls.

## Goals / Non-Goals

**Goals:**
- Persist quizzes and ordered questions tied to existing lesson categories.
- Conceal correct answers until submission.
- Score submissions on the server and snapshot historical question/answer content.
- Keep attempt data private to the submitting user.
- Reuse PRD-002 and PRD-010 authentication and administrator conventions.
- Provide local seed data and accessible React screens.

**Non-Goals:**
- Timed quizzes, certificates, leaderboards, analytics dashboards, AI-generated questions, or mock-email exercises.
- Public sharing or cross-user score visibility.
- Changes to PRD-010 lesson content or route behavior outside optional lesson links.

## Decisions

### Data model

Add SQLAlchemy models and an Alembic migration for:

- `Quiz`: unique slug, title, category foreign key, status, timestamps.
- `QuizQuestion`: quiz foreign key, unique `(quiz_id, display_order)`, display order, type (`MULTIPLE_CHOICE` or `TRUE_FALSE`), question text, explanation, optional lesson foreign key with `ON DELETE SET NULL`, timestamps.
- `QuizOption`: question foreign key, display order, option text, `is_correct`.
- `QuizAttempt`: user foreign key, quiz foreign key, score, total, submitted timestamp.
- `QuizAttemptAnswer`: attempt foreign key, nullable question identifier with `ON DELETE SET NULL`, nullable chosen option identifier with `ON DELETE SET NULL`, `was_correct`, plus snapshots of question text, JSON option snapshots, correct option snapshot, chosen option snapshot, explanation snapshot, and optional lesson-link snapshot.

Use check constraints for status and question type, unique `(quiz_id, display_order)` on quiz questions, unique `(attempt_id, question_id)` on attempt answers, cascade deletion for dependent quiz content, and indexes for user attempts and quiz listings.

### Immutable attempt snapshots

At submission, read the live quiz only for scoring, then copy question text, all option text, the chosen option text, the correct option text, explanation, and lesson link into `QuizAttemptAnswer`. Store option data as a JSON snapshot in attempt-local rows. The review endpoint reads snapshots, not the live quiz, so later edits or deletion do not change old scores or explanations. `question_id` and `chosen_option_id` are nullable and use `ON DELETE SET NULL`; reviews never depend on live question or option rows.

Deleting a quiz or lesson remains an operator/admin concern; foreign keys and response behavior should avoid dangling lesson links and should preserve attempt snapshot text.

### API shape

Add a dedicated `quizzes` backend package:

User routes:

- `GET /quizzes?category=<slug>`: published quizzes with category, question count, latest/best scores.
- `GET /quizzes/{quiz_id}`: concealed published quiz payload.
- `POST /quizzes/{quiz_id}/attempts`: complete answer submission.
- `GET /quizzes/{quiz_id}/attempts`: current user's own attempts.
- `GET /quizzes/attempts/{attempt_id}`: snapshot review only for the owning user; return 404 for every other user.

Admin routes under `/admin/quizzes`:

- create/edit/preview, publish, unpublish, and list.

Mutations require CSRF. All routes re-check active session and current role. User result responses include snapshot review fields and may link to lesson routes.

### Submission validation

Use Pydantic payload models to require exactly one option identifier per question. Fetch all quiz questions/options from PostgreSQL, reject unknown IDs, duplicates, and missing questions before creating an attempt. Score in-process server-side and use a database transaction for attempt plus answer rows. No correct answer or explanation is returned by start/get.

### Publishing validation

Before publish, require 5–10 questions. For multiple choice, require at least 2 options and exactly 1 correct option. For true/false, require exactly 2 options and exactly 1 correct option. Every question requires an explanation. Keep drafts available to admins after a validation failure.

### Frontend

Add `/quizzes`, `/quizzes/:quizId`, `/quizzes/:quizId/results/:attemptId`, and `/admin/quizzes/editor/:quizId?` routes. The runner displays one question, progress such as “3 of 8”, and radio/button controls operable by keyboard. Results use encouraging language, show right/wrong status, explanation, correct answer, and a link back to the optional lesson. The app route guard hides the editor from standard users; API dependencies enforce it again.

### Seed data

Add an idempotent local seed script using existing `LessonCategory` records. Add two published starter quizzes of five questions each in Email scams and Fake websites. The script skips existing stable quiz slugs and requires no external services.

## Risks / Trade-offs

- **[Snapshot JSON duplicates data]** → It is necessary for immutable historical reviews and can be bounded to quiz question/option text.
- **[Quiz edits could race submissions]** → Submission reads and writes in one database transaction; a separate immutable quiz-attempt snapshot prevents later mutation drift.
- **[Large review payloads]** → Limit attempts to the current user and return only attempt snapshot fields.
- **[Incorrect content validation]** → Centralize publish validation and test every question type and count boundary.
- **[PRD-010 lesson links are optional]** → Store only a lesson foreign key and a lesson route snapshot; missing lessons produce text without a broken link.

## Migration Plan

Create Alembic revision `0010_cybersecurity_quizzes` with `down_revision = "0009_learning_centre"`.

Upgrade:
1. Deploy revision `0010_cybersecurity_quizzes` before enabling quiz routes or the seed script.
2. Create `quizzes`, `quiz_questions`, `quiz_options`, `quiz_attempts`, and `quiz_attempt_answers` in that order.
3. Seed the starter quizzes only after migration and against existing `lesson_categories`/`lessons`.

Rollback:
1. Downgrade by dropping `quiz_attempt_answers`, then `quiz_attempts`, then `quiz_options`, then `quiz_questions`, and finally `quizzes`.
2. Do not drop PRD-010 lesson or category tables; preserve Learning Centre data.
3. Operator review may remove quiz seed rows and user attempts explicitly; application rollback does not reinterpret snapshot history as live quiz content.
