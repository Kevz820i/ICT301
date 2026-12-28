# Design

## Context

See [proposal.md](./proposal.md) for the motivation and scope. The application uses FastAPI, SQLAlchemy, PostgreSQL in Docker, React/Vite, pytest, and Vitest. Session authentication and CSRF are already enforced by `get_current_user`, `require_csrf`, and explicit role checks. Administrator routes in the knowledge-library implementation use the same active-user and current-role pattern.

The original PRD marks per-user completion tracking out of scope, but this change request explicitly requires lesson-read tracking. The implementation follows the newer explicit request.

## Goals / Non-Goals

**Goals:**
- Store lessons and categories in PostgreSQL with a reversible Alembic migration.
- Enforce signed-in and administrator-only access in the backend, not only in React.
- Sanitize lesson HTML before persistence and before any response.
- Track read state per user without exposing personal read data through public responses.
- Provide local seed data and simple tag-based related-lesson lookup.
- Preserve existing auth, audit, Docker, and test conventions.

**Non-Goals:**
- Detection-result “Learn more” links; PRD-005 and PRD-008 are not implemented yet.
- External APIs, AI calls, AWS services, quizzes, video hosting, or image uploads.
- Telemetry beyond the lesson-read row and normal security/audit conventions.

## Decisions

### Data model

Add `LessonCategory`, `Lesson`, and `LessonRead` SQLAlchemy models:

- Category: integer id, unique name, unique slug, timestamps.
- Lesson: integer id; title; category foreign key; summary; author foreign key; sanitised body text/HTML; status (`DRAFT`/`PUBLISHED`); tags as JSON; reading-time integer; timestamps.
- LessonRead: composite or unique `(user_id, lesson_id)` with read timestamp.

Use check constraints for status and reading time. Add indexes for category/status and lesson tags where practical. `lesson_reads` is the only table that records personal reading state.

### API shape

Add a dedicated `learning_centre` backend module with signed-in dependency functions and a separate administrator dependency. Mutation routes require CSRF.

User routes:

- `GET /lessons?category=<slug>`
- `GET /lessons/{lesson_id}`
- `POST /lessons/{lesson_id}/read`
- `GET /lessons/related?tag=<stable-tag>`

Administrator routes:

- Category create/edit/remove and lesson create/edit/preview/publish/unpublish under `/admin/lessons`.

List and detail responses contain lesson metadata and safe body only; drafts are excluded for standard users and in the response model. Category removal is refused if lessons are assigned.

### Sanitisation and reading time

Use the `bleach` package and restrict lesson body markup to a small set of headings, paragraphs, emphasis, lists, blockquotes, code, links, and images. Remove disallowed tags and executable attributes. Allow links only for `http`, `https`, and relative paths; reject `javascript`, `data`, and event attributes. Require non-empty `alt` text on every image and remove image elements that omit it. Sanitize on create/edit and again at response serialization as a defence in depth.

Estimate reading time as `max(1, ceil(word_count / 200))`, with word count derived from the sanitized body’s visible text. Recalculate after every edit.

### Frontend

Add `/learning-centre` and `/learning-centre/lessons/:lessonId` routes. A category filter and read tick are loaded from the existing authenticated app state. Add `/admin/learning-centre/editor/:lessonId?` for administrators only. The React route also checks `currentUser.role === "admin"` and is backed by a 403 response in the API.

Use inert rendered lesson HTML only after server sanitisation. Do not use `dangerouslySetInnerHTML` with unsanitised text. Images require alt text in the editor and are displayed as user-provided accessible content only.

### Seed data

Add a local script, for example `backend/scripts/seed_lessons.py`, that inserts five starter lessons only when their stable slug is absent. Each lesson is PUBLISHED and approximately 3–5 minutes by word count. The script uses plain English and no external services.

### Related helper

`GET /lessons/related?tag=...` is signed-in-only and performs a local database JSON/tag match against published lessons. It returns metadata only. Detection result integrations are explicitly deferred, and no stable catalogue mapping is added until PRD-005 and PRD-008 exist.

## Risks / Trade-offs

- **[Sanitising HTML may alter pasted formatting]** → Allow only a documented small safe subset and test script/event URL removal.
- **[Rich lesson bodies can produce unsafe images or links]** → Require image alt text, restrict protocols, and strip unsupported attributes.
- **[Lesson reads create per-user records]** → Store only user, lesson, and timestamp; use uniqueness and no personal notes.
- **[PRD-010 conflicts with its own out-of-scope completion statement]** → Follow the explicit request: implement read tracking now, and describe it in the data model.
- **[Markdown parsing differences]** → Use stored sanitised HTML rather than browser Markdown rendering; all display is server-controlled.
- **[Category deletion with lessons]** → Refuse removal and direct administrators to reassign lessons first.

## Migration Plan

Create Alembic revision `0009_learning_less_centre` or the next available sequential revision. Deploy migrations before application routes. Add categories and seed lessons through the seed script. Rollback drops lesson reads, lessons, and categories in dependency order; it does not remove unrelated auth or knowledge-base tables.

## Open Questions

None. The implementation may use sensible local defaults for category slugs and image protocol restrictions, recorded in code and tests.
