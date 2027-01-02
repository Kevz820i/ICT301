# Tasks: Stage 1 Detection QA Fixes

**Input**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/detection-api.md](./contracts/detection-api.md), [quickstart.md](./quickstart.md), [test-payloads.md](./test-payloads.md)

**Tests**: Requested (BUG-006). Write each story's tests first and confirm they fail.

## Stories

| Story | Priority | Bugs | Delivers |
| :--- | :---: | :--- | :--- |
| US1 | P1 | BUG-001 | Link, domain and sender checks that catch the TC-008 inputs |
| US2 | P1 | BUG-003, BUG-004 | Email checks that catch the TC-005 inputs |
| US3 | P2 | BUG-005 | Routing tag on result cards |
| US4 | P2 | BUG-002 | Advice that matches the warnings shown |

BUG-006 tests sit with the story they cover.

## Phase 1: Setup

- [ ] T001 Create `backend/tests/test_stage1_qa_cases.py` with the exact inputs from `test-payloads.md` as constants and register, login and submit helpers like those in `backend/tests/test_url_domain_sender_api.py`

## Phase 2: Foundational (blocks all stories)

- [ ] T002 Create `backend/app/detection_common.py`: move the shared types and explanations out of `backend/app/email_detection.py`; add the separate email and link weights from `data-model.md` "Rule weights", one-count-per-code summation capped at 100, bands 30/65 and `routing_decision` from `data-model.md` "Result states"
- [ ] T003 [P] Create `backend/app/brand_domains.py`: brands, official domains and aliases, high-risk TLDs, shorteners, risky extensions, multi-part suffixes, and root-domain and brand-matching helpers as decided in `research.md`
- [ ] T004 Update `backend/app/email_detection.py` to use the two new modules, apply the renamed warning signs and count `URGENCY_LANGUAGE` and `THREAT_LANGUAGE` separately (BUG-003)
- [ ] T005 [P] Map the new warning signs to lesson tags in `backend/app/dashboard/suggestions.py`, keeping the old names for stored rows
- [ ] T006 Update expected names, weights and bands in `backend/tests/test_email_detection_rules.py`, `test_url_domain_detection_rules.py`, `test_url_domain_sender_api.py` and `test_sender_detection_rules.py`
- [ ] T007 Add `routing_decision`, `input_type` and nullable `display_text` to `EmailCheckResponse` in `backend/app/schemas.py`, and return them from both endpoints in `backend/app/main.py` (`display_text` stays null until T013)

**Checkpoint**: existing backend tests pass with the new scoring.

## Phase 3: US1 - Link, domain and sender checks (P1, MVP)

**Goal**: The TC-008 inputs are typed, scored, explained and shown defanged.

**Independent test**: Submit `TC-008-A` to `D`, the controls and the `NEG-008` inputs to `/detection/url-domain-sender-check`.

- [ ] T008 [US1] Add `TC-008-A` to `D`, `TC-008-CONTROL`, `NEG-008` (422, no record), auto-detection, defanging and no-network tests to `backend/tests/test_stage1_qa_cases.py`, asserting every listed indicator, score and routing from `spec.md`
- [ ] T009 [US1] Create `backend/app/url_scanner.py` with the URL and domain rules moved from `email_detection.py`, plus brand impersonation, `RISKY_FILE_EXTENSION`, `SUSPICIOUS_PORT` and the official and `.gov.au`/`.edu.au` exemptions
- [ ] T010 [US1] Move the sender rules into `backend/app/url_scanner.py`, adding brand checks on the local part and domain and the `HIGH_RISK_TLD` check
- [ ] T011 [US1] Add input type detection and defanging to `backend/app/url_scanner.py` as in `contracts/detection-api.md`, and re-export the moved functions from `backend/app/email_detection.py`
- [ ] T012 [US1] Make `input_type` optional and auto-detected in `backend/app/schemas.py`, allowing scheme-less paths, per `data-model.md` `LinkCheck.input_type` and `LinkCheck.value`
- [ ] T013 [US1] Use `url_scanner` and return `display_text` in `backend/app/main.py`
- [ ] T014 [US1] Make `bounded_address_preview` in `backend/app/detection_history.py` handle scheme-less URLs, still dropping query and fragment
- [ ] T015 [US1] In `frontend/src/URLDomainSenderCheckPage.jsx`, add a default Auto-detect option, show the detected type, and render `display_text` in `<code>` with the suspicious host marked
- [ ] T016 [US1] Update the link-check test in `frontend/src/App.test.jsx` for auto-detect and defanged, non-clickable output

**Checkpoint**: link checks work end to end.

## Phase 4: US2 - Email checks (P1)

**Goal**: Phishing emails report every expected indicator and the benign email scores 0.

**Independent test**: Submit the `TC-005-A` to `C` fields and the `NEG-005` bodies to `/detection/email-check`.

- [ ] T017 [US2] Add `TC-005-A` to `C`, `NEG-005`, urgency plus threat (30), sensitive-data terms, payment demand, reply-to mismatch and script removal tests to `backend/tests/test_stage1_qa_cases.py`
- [ ] T018 [US2] Add optional fields to `EmailCheckRequest` in `backend/app/schemas.py` per `data-model.md` `EmailCheck.email_text`, `EmailCheck.sender`, `EmailCheck.reply_to` and `EmailCheck.subject`, parsing addresses with `parseaddr`
- [ ] T019 [US2] In `backend/app/email_detection.py`, strip script and style blocks, fall back to pasted headers, and run the text rules on subject and body
- [ ] T020 [US2] In `backend/app/email_detection.py`, broaden threat and credential patterns and add `PAYMENT_DEMAND`, `GENERIC_GREETING` and `RISKY_ATTACHMENT_MENTION` (filenames outside URLs)
- [ ] T021 [US2] In `backend/app/email_detection.py`, add `SENDER_REPLY_TO_MISMATCH` and check the sender domain for brand, look-alike, raw IP and high-risk TLD signs
- [ ] T022 [US2] In `backend/app/email_detection.py`, run body links through `url_scanner` and add `BRAND_IMPERSONATION` for brand mentions with a non-official sender or link, counting each code once
- [ ] T023 [US2] Pass the new fields to the analyser in `backend/app/main.py`, storing only the parsed sender address and 80-character subject preview
- [ ] T024 [US2] Add optional Sender, Reply-To (both `type="text"`) and Subject inputs to `frontend/src/EmailCheckPage.jsx`, sending only filled fields and clearing them after a check
- [ ] T025 [US2] Cover the optional fields in the email test in `frontend/src/App.test.jsx`, and update any expectations in `backend/tests/` changed by the new rules

**Checkpoint**: both check types meet the score table in `spec.md`.

## Phase 5: US3 - Routing tag (P2)

**Goal**: Each result card shows "Resolved Locally" or "Escalated to AI".

**Independent test**: Results at 15, 55 and 100 show the correct tag; only 55 shows the AI note; there is no escalate button.

- [ ] T026 [US3] Add tag, AI note and no-button tests to `frontend/src/App.test.jsx`, and 29/30/64/65 boundary tests to `backend/tests/test_stage1_qa_cases.py`
- [ ] T027 [US3] Show the tag beside score and risk, with the note from `contracts/detection-api.md`, in `frontend/src/EmailCheckPage.jsx`
- [ ] T028 [US3] Show the same tag and note in `frontend/src/URLDomainSenderCheckPage.jsx`
- [ ] T029 [US3] Style the routing tag in `frontend/src/styles.css`

## Phase 6: US4 - Accurate advice (P2)

**Goal**: "No configured warning signs" appears only when there are none.

**Independent test**: A Low result with warnings shows cautionary advice on both pages and in history.

- [ ] T030 [US4] Add Low-with-warnings and Low-without-warnings tests to `frontend/src/App.test.jsx`
- [ ] T031 [US4] Create `frontend/src/detectionAdvice.js` choosing advice from risk level and finding count, per `contracts/detection-api.md`
- [ ] T032 [P] [US4] Use it in `frontend/src/EmailCheckPage.jsx`
- [ ] T033 [P] [US4] Use it in `frontend/src/URLDomainSenderCheckPage.jsx`
- [ ] T034 [P] [US4] Give Low results with findings cautionary advice in `rule_result_metadata` in `backend/app/detection_history.py`

## Phase 7: Polish

- [ ] T035 [P] Update `openspec/specs/email-phishing-detection/spec.md` for the new fields, rules, bands and routing
- [ ] T036 [P] Update `openspec/specs/url-domain-sender-detection/spec.md` for auto-detection, new signs, defanged output and routing
- [ ] T037 [P] Rename and add warning signs in the Indicator Catalogue in `docs/prds/README.md`
- [ ] T038 Run `python -m pytest -q` in `backend/`, then `npm test` and `npm run build` in `frontend/`, and the manual checks in `specs/001-stage1-detection-fixes/quickstart.md`

## Dependencies

Setup → Foundational → US1 → US2 → US3 → US4 → Polish

- US2 needs `url_scanner.py` from US1.
- US3 and US4 need only Foundational, but edit the same pages as US1 and US2, so run them afterwards.

## Parallel Opportunities

| Where | Tasks |
| :--- | :--- |
| Foundational | T003 and T005 alongside T002 |
| US1, US2 | No `[P]` tasks: work is sequential within shared files |
| US3 | None: small, shared test and style files |
| US4 | T032, T033, T034 after T031 |
| Polish | T035, T036, T037 |

## Implementation Strategy

**MVP**: Phases 1 to 3. This fixes link checking and can be demonstrated alone.

Then add US2, US3 and US4, checking each story's independent test before the next.
