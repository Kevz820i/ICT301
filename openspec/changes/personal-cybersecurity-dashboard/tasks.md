# Tasks

## 1. Dashboard read model

- [x] 1.1 Add signed-in `GET /dashboard` aggregation over existing detection, lesson-read, quiz-attempt, and 2FA data; verify owner isolation, exact `"Low risk"`/`"Medium risk"`/`"High risk"` totals, Sydney month boundaries, zero-count months, recent bounded previews, separate lesson/quiz null fields, and training hide behavior with pytest.

## 2. Suggested next-step rules

- [x] 2.1 Add one real-value warning-sign-to-lesson-tag mapping module and add missing tags to existing PRD-010 seeded lessons; verify a real rule-based High-risk check suggests the matching seeded lesson.
- [x] 2.2 Implement deterministic 2FA, recent-30-day High-risk unread lesson, fixed category/quiz fallback, and email-check fallback precedence; verify exact `"Low risk"`, `"Medium risk"`, `"High risk"` values, that the first category by name with published quizzes and no attempt on any quiz in that category yields the lowest-id published quiz, and no cross-user leakage with pytest.

## 3. Dashboard frontend

- [x] 3.1 Extend `DashboardPage` and sign-in landing to fetch `/dashboard`, show KPI tiles, 3-month chart with text alternative, five recent-check links, training tiles, suggested-next-step card, and the brand-new welcome buttons; verify tile, chart/table, empty state, and suggestion UI behavior with Vitest.
