# Design

## Context

See [proposal.md](./proposal.md) for the personal-dashboard outcome. The repository already contains:

- `email_detection_results` for detection history
- `lesson_reads`, `Lesson`, and `LessonCategory` for learning activity
- `QuizAttempt` for quiz attempts
- `User.totp_enabled` for 2FA status
- `GET /history/{id}` as the recent-check detail route
- Existing React `DashboardPage`, auth state, route guards, and dashboard styling

No dashboard migration or new table is required.

## Goals / Non-Goals

**Goals:**
- Return one owner-scoped dashboard payload from a few aggregate queries.
- Use Australia/Sydney calendar boundaries.
- Reuse bounded history previews and existing user/training records.
- Provide deterministic rule-based suggestions.
- Add accessible chart and text alternatives to the existing React dashboard.

**Non-Goals:**
- Cross-user comparisons or PRD-015 platform metrics.
- Export/printing or PRD-012 exercise metrics.
- AI, external APIs, AWS, or new chart dependencies.

## Decisions

### Data model

No model or migration changes. Read existing tables:

- `email_detection_results`: total, high count, month/group counts, recent five
- `lesson_reads`: lesson-read count and unread lesson matching
- `lessons`, `lesson_categories`: published lesson metadata
- `quiz_attempts`: best attempt per quiz and category
- `quizzes`: quiz/category mapping
- `users.totp_enabled`: first suggestion rule

### Dashboard endpoint

Use `GET /dashboard` with `get_current_user`.

Return:

- `totals`: `total_checks`, `high_risk_checks`, `checks_this_month`
- `risk_by_month`: ordered oldest-to-current entries of `month`, `"Low risk"`, `"Medium risk"`, `"High risk"`
- `recent_checks`: five rows with `id`, `created_at`, `input_type`, `preview`, `risk_level`
- `training`: `lessons_read` nullable when zero and `average_quiz_score` nullable when no attempts
- `suggested_next_step`: `type`, `title`, `reason`, `link`
- `is_new_user`

Use exact stored risk levels:

- `Low risk`
- `Medium risk`
- `High risk`

Do not introduce normalized "low"/"medium"/"high" keys for database filtering or High-risk totals.

### Sydney calendar calculations

Use `zoneinfo.ZoneInfo("Australia/Sydney")`. Calculate the start of the current month and the two prior month starts, convert each local boundary to UTC for database predicates, and return zero entries for every month.

The monthly chart is a SQL aggregate over owner checks in the three-month UTC boundary range, grouped by risk. If SQLite test data stores naive UTC timestamps, normalize them before comparing as existing tests do.

### Training averages

Use the user's best attempt per quiz by percentage (`score / total`). The average of these best percentages is rounded to a whole percentage for stable UI display. A missing/zero total is excluded.

Lessons-read count is the count of distinct `lesson_id` rows for the user.

Training fields are omitted or set to null. The design chooses null values in the JSON:

- `training.lessons_read: null` when zero
- `training.average_quiz_score: null` when no attempts

These fields are separate: a lesson read without quiz attempts shows `lessons_read` as an integer and `average_quiz_score` as null.

### Suggested-next-step rules

Evaluate in exact order:

1. If `totp_enabled == false`, suggest `/settings/security` with title "Turn on two-step verification".
2. Find the newest High-risk check in the previous 30 Sydney calendar days. Map its saved warning-sign codes to unread published lesson tags using one small module containing only real PRD-005/008 warning signs and real PRD-010 seed lesson tags.
3. Only consider lesson categories that have at least one published quiz. Choose the first category by category name that has at least one published quiz and no attempt by the user on any quiz in that category. Within that category, suggest the lowest-id published quiz.
4. Suggest `/email-check` with title "Check an email".

The warning-sign mapping uses the real stable codes present in the rule engine:

- `LOOKALIKE_DOMAIN` and `BRAND_IMPERSONATION` → `look-alike-domain`
- `CREDENTIAL_REQUEST` → `credential-request`
- `PAYMENT_REQUEST` → `fake-invoice`
- `URGENCY_LANGUAGE` or `THREAT_LANGUAGE` → `urgency-language`
- `DISGUISED_LINK` or `SHORTENED_URL` or `URL_AT_OBFUSCATION` → `disguised-link`
- `SENDER_ADDRESS_MISMATCH`, `DISPLAY_NAME_DOMAIN_MISMATCH`, or `REPLY_TO_MISMATCH` → `sender-mismatch`
- `RAW_IP_ADDRESS`, `HIGH_RISK_DOMAIN_SUFFIX`, or `EXCESSIVE_SUBDOMAINS` → `suspicious-domain`

Missing real lesson tags must be added to the existing seeded lessons when the seed is updated. A warning code with no matching unread published lesson tag is skipped.

Only a High-risk check with `"High risk"` and `created_at` in the last 30 complete/current Sydney 24-hour periods is eligible.

No AI or external service is used.

### Efficient queries

Use a few owner-scoped queries:

- detection aggregate count and high count
- grouped three-month risk counts
- five newest checks
- lesson-read count and unread/related lesson candidates
- best attempt per quiz/quiz category
- user 2FA field

No query loops over individual checks or lessons.

### Frontend

Extend `DashboardPage` rather than adding a dashboard component or route. Fetch `/dashboard` from existing dashboard page mount and render:

- summary tiles
- stacked or grouped CSS/SVG chart with a screen-reader table
- five recent checks with `/history/{id}` links
- suggested next-step card
- training tiles only when values are non-null
- new-user welcome with email, lesson, and 2FA buttons

The user remains directed to `/dashboard` after sign-in. Dashboard addresses/previews render as text.

Use only these existing frontend routes:

- 2FA setup/settings: `/settings/security`
- lesson: `/learning-centre/lessons/{lessonId}`
- quiz: `/quizzes/{quizId}`
- email check: `/email-check`
- recent check detail: `/history/{checkId}`

## Risks / Trade-offs

- **[Multiple calendar boundaries]** → Centralize Sydney month calculation and test boundary cases.
- **[Warning-sign/lesson tag mapping may miss new tags]** → Use a small explicit mapping and return to checking-email fallback.
- **[Quiz score averaging method may surprise users]** → Document best attempt per quiz in design and UI copy.
- **[Training tile hidden after no activity]** → Use null fields and test absence in response/UI.
- **[Existing dashboard style grows]** → Reuse existing dashboard section/layout conventions and CSS variables.

## Migration Plan

No migration or schema change is required. The endpoint deploys with the existing detection, lesson, quiz, and TOTP tables. Rollback removes route/frontend data rendering and leaves existing tables unchanged.

## Open Questions

None.
