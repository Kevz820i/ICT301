# Contract: Detection API

Both endpoints keep session authentication, the CSRF header and 422 errors that do not echo input.

## `POST /detection/email-check`

```json
{ "email_text": "…", "sender": "a@x.example", "reply_to": "b@y.example", "subject": "…" }
```

Only `email_text` is required.

## `POST /detection/url-domain-sender-check`

```json
{ "value": "commonwealthbank-alerts.xyz" }
```

`input_type` is optional. Explicit `url`, `domain` and `sender` request shapes are unchanged. Auto-detection rejects sentences, phone numbers, empty strings and values over 2,000 characters.

## Response (both)

```json
{
  "id": 1,
  "created_at": "2027-01-02T10:00:00Z",
  "score": 55,
  "risk_level": "Medium risk",
  "routing_decision": "ESCALATED_TO_AI",
  "input_type": "DOMAIN",
  "display_text": "commonwealthbank-alerts[.]xyz",
  "findings": [{ "warning_sign": "BRAND_IMPERSONATION", "explanation": "…" }],
  "result_source": "rules",
  "lesson_links": []
}
```

- `input_type`: `EMAIL`, `URL`, `DOMAIN`, `SENDER`.
- `display_text`: `null` for email. Otherwise only the inspected address, with `hxxp`/`hxxps`, `[.]` in the host and `[@]`; control characters and active content removed. No display name.

## UI

- Render `display_text` as plain text in `<code>`, never as a link.
- The optional email sender field is `type="text"` so it accepts `Name <address>`.
- Show score, risk badge and routing tag together. Tag text is "Resolved Locally" or "Escalated to AI".
- Under "Escalated to AI", note: "AI review is not available yet. This is the rule-based result."
- No escalate button.
- "No configured warning signs were found" appears only when `findings` is empty.
- Low with findings: "Low risk, but minor warning signs were found. Check them and verify the request through a trusted channel."
