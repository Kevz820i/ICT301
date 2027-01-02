# Feature Specification: Stage 1 Detection QA Fixes

**Created**: 2027-01-02 | **Status**: Draft
**Sources**: QA bug report (PRD-005, PRD-008); [test-payloads.md](./test-payloads.md) (exact QA inputs); `docs/copilot_01_technical_fixes_and_features.md`; `docs/copilot_02_url_and_au_domain_intel.md`

## Requirements

- **BUG-001**: The PRD-008 endpoint runs dedicated URL, domain and sender heuristics: missing HTTPS, `@` obfuscation, raw IP host, 4 or more host labels, high-risk TLDs (`.xyz .info .click .top .sbs .gq .tk .ml .cc`), shorteners (`bit.ly tinyurl.com t.co rb.gy ow.ly`), brand look-alikes outside official domains (`mygov ato gov-au auspost medicare linkt commonwealthbank commbank anz westpac nab microsoft paypal amazon apple`), and risky extensions (`.pdf.exe .url .scr .zip`). The response and UI return `input_type` (`URL`, `DOMAIN`, `SENDER`) and defanged, non-clickable display text.
- **BUG-002**: Never say "No configured warning signs were found" when warning signs exist. Low risk with warnings shows cautionary guidance.
- **BUG-003**: Every distinct rule has a positive weight and weights are summed, capped at 100. `THREAT_LANGUAGE` weighs 15 to 20.
- **BUG-004**:
  - Optional `sender` and `reply_to`; `SENDER_REPLY_TO_MISMATCH` (+25) when root domains differ.
  - Body URLs are checked with the PRD-008 heuristics.
  - `CREDENTIAL_REQUEST` (+30) also covers TFN, Tax File Number, BSB, bank account, Medicare number, card details and date of birth when paired with confirm, verify, update or log in.
  - `PAYMENT_DEMAND` (+20): unpaid fees, fines, tolls, customs, remittance, gift cards.
  - `BRAND_IMPERSONATION` (+25): a known brand is mentioned but the sender or a link uses a non-official domain.
  - `GENERIC_GREETING` (+10): `Dear Customer`, `Taxpayer`, `Recipient`, `Member`, `User`, `Road User`.
  - `RISKY_ATTACHMENT_MENTION` (+20): dangerous attachment filenames mentioned in the subject or body.
  - `THREAT_LANGUAGE` also catches forfeiture and "account suspended" wording.
  - Subject text is checked by the text rules; the sender domain is checked by the domain rules.
- **BUG-005**: Routing is set strictly by score band, and the response and result card show it:

  | Score | Risk | `routing_decision` | Tag |
  | :--- | :--- | :--- | :--- |
  | 0 to 29 | Low | `RESOLVED_LOCALLY` | Resolved Locally |
  | 30 to 64 | Medium | `ESCALATED_TO_AI` | Escalated to AI |
  | 65 to 100 | High | `RESOLVED_LOCALLY` | Resolved Locally |

- **BUG-006**: Automated pytest cases `TC-005-A` to `TC-005-C`, `TC-008-A` to `TC-008-D`, `TC-008-CONTROL`, `NEG-005` and `NEG-008`.
- **Added by the payload file**: `SUSPICIOUS_PORT` (+15) for URL ports other than 80 and 443.
- **Warning sign names**: follow the payload file (`HIGH_RISK_TLD`, `RAW_IP_HOSTNAME`), and update the PRD Indicator Catalogue to match.

## Constraints

- No network requests, DNS lookups or redirect following on submitted values.
- Submitted content is never logged or stored beyond the bounded previews in `docs/constitution-notes.md`.
- All scans are Stage 1 rules only. No Bedrock or other AI call is added.

## Success Criteria

| Case | Score | Risk | Routing |
| :--- | :--- | :--- | :--- |
| `TC-005-A`, `TC-005-B`, `TC-008-A`, `TC-008-D` | at least 65 | High | Resolved Locally |
| `TC-008-B`, `TC-008-C` | 55 | Medium | Escalated to AI |
| `TC-005-C`, `TC-008-CONTROL` | 0, no signs | Low | Resolved Locally |
| `NEG-005`, `NEG-008` | HTTP 422, no scan record | | |

Each case also reports every indicator listed for it in the payload file.

## Out of Scope

- Prompt-injection detection (`TC-005-D`, `TC-005-E`).
- The manual "Escalate to AI" button, its endpoint and any Bedrock call.
- Merging the two check pages into a tabbed workspace.
- Rules no test needs: punycode, path keywords, elevated-risk TLDs, free hosting, URL length.
