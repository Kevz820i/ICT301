# Proposal

## Why

Signed-in users need short, accessible cybersecurity lessons that turn phishing warning signs into practical knowledge. Administrators need a controlled local workflow to author, preview, publish, and update those lessons without application-code changes.

## What Changes

- Add lesson categories and lessons with draft/published lifecycle, sanitised body content, reading-time estimates, and last-updated metadata.
- Add per-user lesson-read tracking so the Learning Centre can identify completed lessons.
- Add signed-in user APIs for listing/filtering published lessons, reading one published lesson, marking it read, and resolving simple related lessons by tag.
- Add administrator-only APIs for category management and lesson create/edit/preview/publish/unpublish workflows.
- Add a Learning Centre directory, article reader, and administrator editor/preview experience in the React frontend.
- Add five plain-English starter lessons and a local seed script.
- Add backend and frontend tests for publication isolation, administrator authorisation, sanitisation, read tracking, and editor reachability.

This change does not implement links from detection results or add AI, external APIs, AWS, quiz, or video functionality.

## Capabilities

### New Capabilities

- `cybersecurity-learning-centre`: Published lesson browsing and reading, administrator lesson and category management, server-side content sanitisation, reading-time estimates, per-user read tracking, and tag-based related-lesson lookup.

### Modified Capabilities

None.

## Impact

- PostgreSQL/SQLAlchemy models and an Alembic migration for categories, lessons, and lesson reads.
- FastAPI routes under the existing authentication and CSRF patterns, with explicit administrator role checks.
- React routes/components for `/learning-centre`, lesson articles, and `/admin/learning-centre/editor`.
- Bleach or an equivalent server-side HTML sanitiser and deterministic reading-time calculation.
- Local seed script and focused pytest/Vitest coverage.
