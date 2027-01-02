# Research: Stage 1 Detection QA Fixes

## Root causes

| Bug | Cause | Where |
| :--- | :--- | :--- |
| BUG-001 | Brand list has only five global brands, and no rule reads the sender local part. The email check runs no URL, domain or sender rules on plain values. | `backend/app/email_detection.py` |
| BUG-002 | `adviceFor` returns the "no warning signs" text for every Low result. | `EmailCheckPage.jsx`, `URLDomainSenderCheckPage.jsx` |
| BUG-003 | `if urgency or threat` adds the urgency weight once. This was deliberate and a test asserts it. | `analyze_email` |
| BUG-004 | No sender or reply-to fields, no URL heuristics on body links, narrow regexes. | `analyze_email`, `schemas.py` |
| BUG-005 | High starts at 70 and there is no routing field. | `risk_level_for_score` |

Current scores for the TC-008 inputs:

| Input | Email check | PRD-008 check |
| :--- | :---: | :---: |
| TC-008-A | 0 | 95 |
| TC-008-B | 0 | 20 |
| TC-008-C | 0 | 0 |

The reported all-zero results therefore match submission through the email form, or an out-of-date server. The plan covers both paths.

## Decisions

Owner decisions of 2027-01-02 override the other sources.

| Topic | Decision | Rationale / alternative rejected |
| :--- | :--- | :--- |
| Prompt injection | Out of scope. | Owner decision; the bug report had asked for it. |
| Routing | 30 to 64 escalates; 0 to 29 and 65+ resolve locally. | Owner decision. The payload file and `copilot_01` escalate everything from 30. |
| AI label | Tag reads "Escalated to AI", with a note that AI review is not available yet. | No AI stage exists, so the note avoids implying a review happened. |
| Routing requirement | Trace to PRD-005 FR-005. | The report cites FR-006, which is the discard requirement in the repo PRD. |
| Stored risk values | Keep `Low risk`, `Medium risk`, `High risk`. | History filters and the dashboard depend on them. `LOW`/`MEDIUM`/`HIGH` enums would need a migration. |
| Sign names | Payload file names. `SENDER_REPLY_TO_MISMATCH`, `PAYMENT_DEMAND`, `HIGH_RISK_TLD` and `RAW_IP_HOSTNAME` replace `REPLY_TO_MISMATCH`, `PAYMENT_REQUEST`, `HIGH_RISK_DOMAIN_SUFFIX` and `RAW_IP_ADDRESS`. | Owner decision. Keep old lesson mappings for stored rows. |
| `PAYMENT_DEMAND` | Absorbs the old payment patterns. | Keeping both would count one demand twice. |
| Attachment vs URL extension | `RISKY_ATTACHMENT_MENTION` reads filenames outside URLs; `RISKY_FILE_EXTENSION` reads URL paths. | `TC-005-A` names its attachment in plain text. One file is never counted twice. |
| Lists | Union of the report, `copilot_02` Tier 1 and existing values. | Avoids losing current coverage. |
| Brand matching | Split hosts on `.` and `-`. Names of six or more characters match as substrings; shorter names match whole tokens or listed aliases such as `myato`. | Substring matching of `ato`, `nab`, `anz` would flag ordinary words. |
| Typo look-alikes | Similarity matching only for brand names of five or more characters. | `kato` would otherwise resemble `ato`. |
| Root domain | Small suffix list covering Australian second-level suffixes, `co.uk`, `co.nz`. | No new public-suffix dependency. |
| Subdomains | 4 or more labels, counting a multi-part suffix as one and ignoring `www`; official and `.gov.au`/`.edu.au` hosts are exempt. | A literal label count flags `mail.shop.com.au`. |
| Input type | `input_type` becomes optional and is auto-detected; explicit values still work. | Keeps current clients working. |
| Scheme-less path (`bit.ly/x`) | Treat as URL without `MISSING_HTTPS`. | There is no scheme to judge. |
| Module layout | `url_scanner.py`, `brand_domains.py`, `detection_common.py` beside `email_detection.py`. | Avoids a circular import and matches the flat `app/` layout. |
| Sender header values | Parse with `parseaddr`, not `strip_active_content`. | The HTML stripper would delete `<user@domain>`. |

## Test case inputs

Fixtures use the exact text in [test-payloads.md](./test-payloads.md). Gaps found by tracing them against the current code:

| Case | Gap |
| :--- | :--- |
| `TC-005-A` | "permanently forfeited" and "account suspended" match no threat pattern; the `.pdf.exe` name is not in a URL; "Dear Taxpayer" has no rule. |
| `TC-005-B` | The `.info` domain appears only in the sender address. |
| `TC-008-D` | Port 81 has no rule. |

The sender value is `Name <address>`, so the form field must be `type="text"`.

## Accepted risks

- A legitimate third-party email that mentions a brand gets `BRAND_IMPERSONATION` (25, Low, with a warning).
- "We will never ask you to confirm your password" can match `CREDENTIAL_REQUEST`.
- A lone sender/reply-to mismatch drops from Medium (30) to Low (25).
- Text such as "Node.js" can read as an attachment filename (20, Low).
