# Design

## Context

See [proposal.md](./proposal.md) and PRD-009 history for the owner/privacy boundaries. PRD-009 already owns bounded detection previews and owner-safe result detail. Feedback attaches to `email_detection_results` and uses no separate result table.

## Goals / Non-Goals

**Goals:**
- Add feedback and comment persistence with audit-like lifecycle fields.
- Prevent duplicate open reports at database and API levels.
- Keep comment text plain and bounded.
- Reuse history previews and existing auth/CSRF patterns.
- Provide a reusable status-transition service for PRD-017.

**Non-Goals:**
- PRD-017 admin review queue or resolve screens.
- Changing original detection results or sending notifications.
- Telemetry, attachments, lesson/quiz feedback, or HTML comments.

## Decisions

### Data model

Add:

- `DetectionFeedback`: id, `user_id`, `result_id`, reason, status, outcome, admin_note, created/updated/resolved timestamps.
- `DetectionFeedbackComment`: id, `feedback_id`, `author_id`, text, created_at.

Use check constraints for reason/status/outcome values. Create a partial unique index on `result_id` where status is `SUBMITTED` or `IN_REVIEW`, preventing duplicates without blocking resolved history.

Both author and feedback foreign keys use normal owner/cascade policy: deleting a user removes their feedback/comments; deleting a detection result removes linked feedback per future PRD-020 behavior.

### Migration

Run `alembic heads` before creating the migration. The current single head is `0011_detection_history_metadata`; migration `0012_phishing_detection_feedback` uses that as `down_revision`.

Upgrade creates both tables, constraints/checks, indexes, and the partial unique index. Downgrade drops comments then feedback, preserving detection/history tables.

### API

User routes:

- `POST /history/{result_id}/feedback`
- `POST /feedback/{feedback_id}/comments`
- `GET /feedback`
- `GET /feedback/{feedback_id}`

Submission validates reason enum and optional comment length <=500. It owner-checks the result and uses owner+result predicates for identical 404 behavior.

Duplicate open report returns 409 with `feedback_id` in the response. Resolved reports release the partial unique constraint and allow a new report.

List/detail use owner-only predicates and use result previews from PRD-009 fields. Detail returns comments oldest/newest consistently as chronological created_at/id order.

History detail gets `open_feedback` metadata:

- `open_feedback: true/false`
- `open_feedback_id: integer or null`

### Status service

Add a small `feedback_status.py` service that:

- validates transitions among `SUBMITTED`, `IN_REVIEW`, `RESOLVED`
- sets `updated_at`
- sets `resolved_at` and outcome on resolve
- returns the feedback model

No admin route invokes it in this change; PRD-017 can reuse it and test it directly.

### Frontend

Existing history detail in `HistoryPage.jsx` adds the report form and already-reported state. The form uses radio reasons and an optional textarea with live `500 - length` counter and privacy reminder.

Add `/feedback` and `/feedback/{feedbackId}` routes. `My feedback` navigation appears beside My history. List cards show status badges and resolved outcome/admin note. Detail displays comments as plain text.

### Privacy

Feedback comments are text-only and rendered via React text nodes. They are not HTML/sanitised markup. Submission does not store scan body or URL text; only the bounded existing result preview is used for feedback list rows.
