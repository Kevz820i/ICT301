# Tasks

## 1. Shared sender rules

- [x] 1.1 Extend the existing shared detector once for sender-address, display-name/domain, and reply-to mismatch checks, reusing its brand rules; verify pytest covers each catalogue name, non-mismatch cases, and unchanged PRD-005 results.

## 2. URL and domain rules

- [x] 2.1 Add deterministic URL/domain checks and fixed weights for the applicable catalogue indicators; verify pytest covers positive and negative cases, score bands, IDNA normalization, and that no URL or DNS lookup is attempted.

## 3. Input validation and sanitization

- [x] 3.1 Add typed URL/domain/sender request validation, active-content removal, and the 2,000-character total limit; verify pytest covers each valid input type, malformed values, active markup, and boundary lengths. Verify rejected requests create no result record in Task 4's endpoint tests.

## 4. Authenticated scan API

- [x] 4.1 Add the authenticated scan endpoint using the existing `EmailDetectionResult` model; verify pytest covers authentication/CSRF, metadata-only persistence, owner association, invalid requests creating no result record, absence of submitted values from logs, and medium-risk rule results when AI is unavailable.

## 5. Signed-in check page

- [x] 5.1 Add the dashboard entry and URL/domain/sender page with plain-text inspected values, highlighted findings, advice, and no broken lesson links; verify frontend tests cover submission, result rendering, non-clickable values, clearing client-held values on reset/navigation, and no submitted-value persistence in the API or history.

## 6. Learning-centre lesson links

- [x] 6.1 Add unread/read published PRD-010 “Learn more” links to email and URL/domain/sender result pages using the shared warning-sign → lesson-tag mapping; verify one backend result test and one Vitest result test, and return no link when no lesson matches.
