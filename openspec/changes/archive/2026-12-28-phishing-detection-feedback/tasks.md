# Tasks

## 1. Feedback migration and models

- [x] 1.1 Run `alembic heads`, create migration `0012_phishing_detection_feedback` from the confirmed single head `0011_detection_history_metadata`, and add DetectionFeedback/DetectionFeedbackComment models with enums/checks, partial open-report uniqueness, timestamps, and comment 500-character constraint; verify migration, model parity, and exactly one head with focused tests.

## 2. Feedback status service

- [x] 2.1 Add reusable status-transition logic for SUBMITTED → IN_REVIEW → RESOLVED, outcome/admin note, and resolved timestamps; verify status changes and invalid transition behavior with unit tests.

## 3. Feedback submission and comments API

- [x] 3.1 Add owner-only report submission and open-report 409 existing-ID behavior, comment validation/500-character limit, resolved-comment refusal, and comment history; verify own/foreign/missing result ownership and duplicate open report behavior with pytest.

## 4. Feedback list/detail and history indicator

- [x] 4.1 Add owner-only `GET /feedback` and `GET /feedback/{id}`, include bounded result preview/status/outcome/admin note, and add open-feedback metadata to history detail; verify newest-first owner isolation, resolved data, and comment rendering fields with pytest.

## 5. Feedback frontend

- [x] 5.1 Add the history-detail report form/already-reported state, My Feedback navigation/list/detail UI, status badges, outcome/admin note, live 500-character counter, and plain-text comments; verify report form, duplicate state, comment-limit guidance, and My Feedback list with Vitest.
