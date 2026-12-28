# Tasks

## 1. Lesson database foundation

- [x] 1.1 Add LessonCategory, Lesson, and LessonRead SQLAlchemy models plus a sequential Alembic migration; verify model constraints and migration behavior with focused model/migration tests.

## 2. Safe lesson content

- [x] 2.1 Add the Bleach sanitiser and 200-word-per-minute reading-time helper, including image alt-text and unsafe URL rules; verify sanitising, reading-time, and word-count tests.

## 3. Signed-in lesson APIs

- [x] 3.1 Add published-list/category filtering, published detail, mark-read, and tag-based related endpoints; verify published visibility, draft hiding, read ticks, category filtering, and unauthenticated refusal with pytest.

## 4. Administrator lesson and category APIs

- [x] 4.1 Add administrator-only category create/edit/remove and lesson create/edit/preview/publish/unpublish APIs with CSRF; verify standard-user refusal, draft preview, publish visibility, unpublish hiding, and category reuse protection with pytest.

## 5. Starter lessons and related lookup

- [x] 5.1 Add a local idempotent seed script for five starter lessons and complete the local tag-based related helper; verify five-seed creation, no duplicate reruns, 3–5 minute reading estimates, and published-only tag matches with pytest.
- [x] 5.2 Leave a note in this task set that PRD-005 and PRD-008 detection links are deferred; do not add any “Learn more” link to detection-result UI in this change.

## 6. Learning Centre frontend

- [x] 6.1 Add authenticated Learning Centre category filtering, lesson directory, read ticks, and lesson reader routes; verify loading, filtering, read state, and safe article display with a few Vitest tests.

## 7. Administrator editor frontend

- [x] 7.1 Add administrator-only editor routes with category management, create/edit, draft preview, publish/unpublish, alt-text guidance, and refusal of standard-user access; verify editor visibility and primary publish/preview actions with Vitest.
