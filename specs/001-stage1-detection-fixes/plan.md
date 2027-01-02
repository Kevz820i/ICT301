# Implementation Plan: Stage 1 Detection QA Fixes

**Branch**: `kevz820i-reimagined-tribble` | **Date**: 2027-01-02 | **Spec**: [spec.md](./spec.md)

## Summary

Fix six QA bugs in the rule-based detector. Move URL, domain and sender analysis into its own module with an Australian brand allowlist, reuse it for email body links, sum all rule weights, recalibrate the bands and show accurate advice and routing.

## Technical Context

**Language/Version**: Python (local 3.14), JavaScript with React 19

**Primary Dependencies**: FastAPI, Pydantic 2, SQLAlchemy 2, Vite 7; no new packages

**Storage**: existing `email_detection_results` table; no migration

**Testing**: pytest, Vitest with React Testing Library

**Target Platform**: web app (API plus browser client)

**Project Type**: web service and single-page frontend

**Performance Goals**: email rules within 3 s, link rules within 2 s

**Constraints**: static analysis only; no network or AI calls; no retention of submitted content

**Scale/Scope**: 2 endpoints, 2 result pages, 20 warning signs

## Constitution Check

`.specify/memory/constitution.md` is an unfilled template, so it defines no gates. The non-negotiable rules in `docs/constitution_brief.md` are used instead.

| Gate | Before research | After design |
| :--- | :---: | :---: |
| No retention or logging of submissions | Pass | Pass: `display_text` is response only |
| Active content stripped; no visits to links | Pass | Pass |
| Submitted text cannot change system behaviour | Pass | Pass: rules only, no model reads the text; injection scoring deferred |
| AI failure never shows Low | Pass | Pass: Medium stays Medium |
| Automatic Bedrock escalation of Medium | Deferred | Deferred: PRD-007 not built; labelled only |
| Unit, integration and end-to-end tests | Partial | Partial: no Playwright setup exists |

## Project Structure

```text
specs/001-stage1-detection-fixes/
  spec.md, plan.md, research.md, data-model.md, quickstart.md, contracts/, test-payloads.md

backend/app/
  detection_common.py   new: findings, weights, explanations, bands, routing
  brand_domains.py      new: brands, official domains, TLDs, shorteners
  url_scanner.py        new: URL/domain/sender rules, type detection, defanging
  email_detection.py    email rules; reuses url_scanner
  schemas.py            new request and response fields
  main.py               pass new fields through
  detection_history.py  advice for Low with findings
  dashboard/suggestions.py  lesson tags for new signs
backend/tests/
  test_stage1_qa_cases.py   new
frontend/src/
  EmailCheckPage.jsx, URLDomainSenderCheckPage.jsx, detectionAdvice.js (new), App.test.jsx
```

**Structure Decision**: keep the existing web app layout.

## Implementation Order

Each step adds its failing tests first.

1. **Shared scoring** (BUG-003, BUG-005): weights, independent summation, bands 30/65, `routing_decision`.
2. **Link scanner** (BUG-001): brand allowlist, root-domain helper, URL/domain/sender rules, type detection, defanging.
3. **Email rules** (BUG-004): optional fields, script removal, subject and sender-domain checks, body-link scan, new and broader patterns (threat, credential, payment, greeting, attachment mention).
4. **API**: request and response fields, advice, lesson tags.
5. **Frontend** (BUG-002, 001, 005): shared advice function, optional email fields, auto-detect option, defanged display, routing tag.
6. **Tests and docs** (BUG-006): TC, control and negative cases using the exact [payloads](./test-payloads.md); update `openspec/specs` for both capabilities and rename and add signs in the `docs/prds/README.md` catalogue.

## Existing Tests That Must Change

These assert the old behaviour:

- `test_email_detection_rules.py`: weights, names, the combined urgency/threat count, the 69/70 boundary. A `paypal.com` disguised link now also flags brand impersonation.
- `test_url_domain_detection_rules.py` and `test_url_domain_sender_api.py`: new weights; lone reply mismatch becomes 25, Low.
- `test_sender_detection_rules.py`: renamed reply-to sign.
- `App.test.jsx`: inspected values are now defanged.
- History, dashboard and feedback tests: check any that depend on scores.

## Complexity Tracking

No violations to justify.
