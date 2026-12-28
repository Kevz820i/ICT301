# Tasks

## 1. Database and migration

- [x] 1.1 Add Quiz with unique slug, QuizQuestion with unique (quiz_id, display_order), QuizOption with display_order, QuizAttempt, and deletion-safe QuizAttemptAnswer snapshot models plus a sequential Alembic migration; verify model constraints, nullable ON DELETE SET NULL foreign keys, migration behavior, and fixed question/option ordering with focused model/migration tests.

## 2. Quiz serving and attempt scoring

- [x] 2.1 Add signed-in published quiz list/detail APIs, conceal correct answers and explanations, calculate latest/best percentages, and list the current user's attempts; verify published visibility, category/question counts, "6 / 8 (75%)" formatting, hidden keys, incomplete/unpublished refusal, and per-user attempt privacy with pytest.
- [x] 2.2 Add server-side submission scoring, immutable attempt-answer snapshots, and GET /quizzes/attempts/{attempt_id}; verify score/explanation output, saved attempts, another-user 404, refreshable owner review, and that deleting a question after an attempt leaves its snapshot review readable with pytest.

## 3. Administrator quiz management

- [x] 3.1 Add administrator-only list/create/edit/preview/publish/unpublish APIs with CSRF and publication validation for 5–10 questions, explanations, and option structure; verify admin draft listing, concealed draft preview, standard-user 403 behavior, 4/11 question rejection, 5/10 boundary acceptance, and 0/2-correct and option-count rejection with pytest.

## 4. Seed data

- [x] 4.1 Add an idempotent local seed for two published five-question starter quizzes with unique slugs in existing Email scams and Fake websites categories; verify seed counts, rerun behavior, slug skip behavior, fixed question/option order, and published status with pytest.

## 5. Quiz frontend

- [x] 5.1 Add the authenticated quiz directory, one-question-at-a-time runner, progress indicator, submission flow, results/review screen, lesson links, and encouraging copy; verify loading, keyboard-operable controls, progress, result review, and no shaming text with Vitest.

## 6. Administrator quiz editor frontend

- [x] 6.1 Add administrator-only quiz editor routes for create/edit, question/option management, preview, publish, and unpublish; hide the editor from standard users and verify primary editor/publish actions with Vitest.
