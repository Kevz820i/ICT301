# Proposal

## Why

Users need a safe, owner-only way to report a suspected false positive or missed threat on an existing phishing scan and to understand later review outcomes. Feedback should reuse the existing detection-result record and PRD-009 history privacy boundaries without changing the original scan.

## What Changes

- Add `detection_feedback` and `detection_feedback_comments` persistence with an additive Alembic migration.
- Prevent one result from having more than one open `SUBMITTED` or `IN_REVIEW` feedback report.
- Add owner-only submit, comment, list, and detail APIs for feedback.
- Extend history detail with open-feedback status and feedback ID.
- Provide a reusable feedback status-transition service for later PRD-017 review work.
- Add the history-detail report form and `My feedback` React page, preserving existing auth/CSRF patterns.
- Add backend and Vitest tests for duplicate/open reports, comments, ownership, 500-character limits, resolution outcomes, and plain-text rendering.

This change does not add PRD-017 admin review screens, result correction, lesson/quiz feedback, email notifications, or telemetry.

## Capabilities

### New Capabilities

- `phishing-detection-feedback`: Owner-only scan feedback submission, open-report prevention, comment history, resolution status, and My Feedback UI.

### Modified Capabilities

None.

## Impact

- Add two tables and a partial unique index through Alembic.
- FastAPI feedback routes and status-transition service.
- Existing history detail gains open-report metadata.
- React report form on history detail and `/feedback` feedback list/detail routes.
- No changes to existing detection result scoring or new raw-content storage.
