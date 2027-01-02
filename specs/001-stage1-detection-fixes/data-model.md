# Data Model: Stage 1 Detection QA Fixes

No table change or Alembic migration. `routing_decision` is derived from the score, and `display_text` is never stored.

## Request entities

| Entity | Field | Rules |
| :--- | :--- | :--- |
| EmailCheck | `email_text` | required, 20 to 20,000 characters |
| | `sender`, `reply_to` | optional, up to 320 characters, must parse to one address |
| | `subject` | optional, up to 998 characters |
| LinkCheck | `input_type` | optional `url`, `domain`, `sender` |
| | `value` or sender fields | 2,000 characters in total |

Explicit `sender`, `reply_to` and `subject` take priority over pasted headers. History previews keep their current limits.

## Rule weights

| Warning sign | Email | URL / domain / sender |
| :--- | :---: | :---: |
| `URGENCY_LANGUAGE` | 15 | |
| `THREAT_LANGUAGE` | 15 | |
| `CREDENTIAL_REQUEST` | 30 | |
| `PAYMENT_DEMAND` | 20 | |
| `RISKY_ATTACHMENT_MENTION` | 20 | |
| `GENERIC_GREETING` | 10 | |
| `SENDER_REPLY_TO_MISMATCH` | 25 | 25 |
| `BRAND_IMPERSONATION` | 25 | 30 |
| `LOOKALIKE_DOMAIN` | 35 | 35 |
| `DISGUISED_LINK` | 30 | 30 |
| `URL_AT_OBFUSCATION` | 35 | 35 |
| `RAW_IP_HOSTNAME` | 35 | 35 |
| `HIGH_RISK_TLD` | 25 | 25 |
| `SUSPICIOUS_PORT` | 15 | 15 |
| `SHORTENED_URL` | 25 | 25 |
| `RISKY_FILE_EXTENSION` | 25 | 25 |
| `EXCESSIVE_SUBDOMAINS` | 15 | 15 |
| `MISSING_HTTPS` | 15 | 15 |
| `SENDER_ADDRESS_MISMATCH` | | 20 |
| `DISPLAY_NAME_DOMAIN_MISMATCH` | | 20 |

Each code counts once per scan, even across several links. The score is `min(100, sum)`.

## Result states

| Score | `risk_level` | `routing_decision` |
| :--- | :--- | :--- |
| 0 to 29 | Low risk | `RESOLVED_LOCALLY` |
| 30 to 64 | Medium risk | `ESCALATED_TO_AI` |
| 65 to 100 | High risk | `RESOLVED_LOCALLY` |

Expected scores: `TC-005-A` = 100, `TC-005-B` = 100, `TC-005-C` = 0, `TC-008-A` = 100, `TC-008-B` = 55, `TC-008-C` = 55, `TC-008-D` = 90.
