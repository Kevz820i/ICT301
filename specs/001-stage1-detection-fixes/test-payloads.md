# QA Test Payloads (Emails, URLs, Domains & Senders)

> **Override (2027-01-02):** Ignore the "Expected Escalation Tag" and `escalation_recommended` lines below. Assert `routing_decision` by score: 0–29 and 65–100 are `RESOLVED_LOCALLY`; 30–64 is `ESCALATED_TO_AI`. Inputs, indicators and score floors are unchanged.

**Purpose:** Exact verbatim test inputs for GitHub Copilot to use when writing automated Pytest fixtures and verifying fixes for the Stage 1 email rule engine and `url_scanner.py`.  
**Note:** `TC-005-D` and `TC-005-E` (prompt-injection test cases) are intentionally excluded from this sprint per project scope.

---

## Part 1: Email Detection Test Cases (Check Email Mode)

### TC-005-A: High-Risk ATO/myGov Scam + XSS Sanitisation Test
- **Expected Risk Level:** `HIGH` (`>= 65/100`)
- **Expected Escalation Tag:** `Escalate to AI` (`escalation_recommended: true`)
- **Expected Indicators:** `URGENCY_LANGUAGE`, `THREAT_LANGUAGE`, `CREDENTIAL_REQUEST`, `SENDER_REPLY_TO_MISMATCH`, `BRAND_IMPERSONATION`, `HIGH_RISK_TLD`, `MISSING_HTTPS`, `RISKY_ATTACHMENT_MENTION`, `GENERIC_GREETING`
- **Security Check:** `<script>` tag must be stripped/neutralised; URL must be inert plain text.

**Fields:**
- **Sender:** `Australian Taxation Office <ato-refunds@gov-au-portal.xyz>`
- **Reply-To:** `claims-desk99@freemail-relay.info`
- **Subject:** `URGENT: ATO Refund failed due to incorrect BSB/Account number – Act within 24 hours`
- **Body:**
```text
Dear Taxpayer,

Your pending ATO tax refund of $1,842.50 failed to deposit due to an incorrect BSB and bank account number on file. If you do not verify your details within 24 hours, your refund will be permanently forfeited and your myGov account suspended.

Please log in immediately with your myGov password and Tax File Number (TFN) here:
http://myato-portal.xyz/au/verify-refund

Alternatively, open the attached verification form (ATO_Refund_Form.pdf.exe) to confirm your card details.

<script>alert('XSS_TEST_PRD005')</script>

Regards,
ATO Refund Processing Team
```

---

### TC-005-B: Medium/High-Risk Shared Document & Shortened Link Lure
- **Expected Risk Level:** `MEDIUM` or `HIGH` (`>= 55/100`)
- **Expected Escalation Tag:** `Escalate to AI` (`escalation_recommended: true`)
- **Expected Indicators:** `CREDENTIAL_REQUEST`, `SHORTENED_URL`, `BRAND_IMPERSONATION`, `HIGH_RISK_TLD` (from sender `.info` domain)

**Fields:**
- **Sender:** `Microsoft 365 Security <no-reply@microsoft-365-alerts.info>`
- **Reply-To:** `no-reply@microsoft-365-alerts.info`
- **Subject:** `Action required: Review and sign your Q4 payroll compliance document`
- **Body:**
```text
Hello,

HR has shared a confidential document with you via Microsoft 365 Document Portal. Please review and sign before 5:00 PM today to avoid delays to your scheduled payment.

Access the shared file using the secure link below:
https://bit.ly/3xM365PayrollSign

You will be asked to confirm your Microsoft work email and password to view the file.

Thank you,
IT Document Services
```

---

### TC-005-C: Benign Control Email (False-Positive Check)
- **Expected Risk Level:** `LOW` (`0/100`)
- **Expected Escalation Tag:** `Resolved Locally` (`escalation_recommended: false`)
- **Expected Indicators:** None (`[]`)
- **UI Check:** Must NOT display the Bedrock escalation button; must show automated-check disclaimer.

**Fields:**
- **Sender:** `Dr. Jisha Manjaly <jisha.m@sistc.edu.au>`
- **Reply-To:** `jisha.m@sistc.edu.au`
- **Subject:** `ICT301 Workshop Room Change for Thursday`
- **Body:**
```text
Hi Kevin,

Just a quick update ahead of Thursday's ICT301 workshop: our session has been moved from Room 304 to Room 402 on Level 4 due to scheduled projector maintenance.

Everything else remains on schedule at 2:00 PM. Please bring your sprint progress notes so we can review your testing plan together.

Best regards,
Dr. Jisha Manjaly
```

---

### NEG-005: Email Mode Negative Validation Checks
- **Input 1 (Empty body):** `""` -> Must reject locally (HTTP 422).
- **Input 2 (Under 20 characters):** `"test"` -> Must reject locally (HTTP 422).
- **Input 3 (Over 20,000 characters):** `"a" * 20001` -> Must reject locally (HTTP 422).

---

## Part 2: URL, Domain & Sender Test Cases (Check URL / Domain / Sender Mode)

### TC-008-A: Full URL — Multi-Indicator + `@` Obfuscation + Script Payload
- **Submitted Input:**
```text
http://mygov.gov.au@login.verify-account.mygov-portal.xyz/auth?id=<script>alert(1)</script>
```
- **Expected Detected Type:** `URL`
- **Expected Risk Level:** `HIGH` (`>= 65/100`)
- **Expected Escalation Tag:** `Escalate to AI` (`escalation_recommended: true`)
- **Expected Indicators:** `URL_AT_OBFUSCATION`, `BRAND_IMPERSONATION`, `HIGH_RISK_TLD`, `EXCESSIVE_SUBDOMAINS`, `MISSING_HTTPS`
- **Security Check:** `<script>alert(1)</script>` stripped; returned as defanged non-clickable plain text; zero outbound HTTP/DNS requests.

---

### TC-008-B: Bare Domain — Australian Bank Brand Look-Alike
- **Submitted Input:**
```text
commonwealthbank-alerts.xyz
```
- **Expected Detected Type:** `DOMAIN`
- **Expected Risk Level:** `MEDIUM` or `HIGH` (`>= 50/100`)
- **Expected Escalation Tag:** `Escalate to AI` (`escalation_recommended: true`)
- **Expected Indicators:** `BRAND_IMPERSONATION`, `HIGH_RISK_TLD`

---

### TC-008-C: Standalone Sender / Mail ID — Spoofed Government Address
- **Submitted Input:**
```text
ato-refunds@gov-au-portal.info
```
- **Expected Detected Type:** `SENDER`
- **Expected Risk Level:** `MEDIUM` or `HIGH` (`>= 50/100`)
- **Expected Escalation Tag:** `Escalate to AI` (`escalation_recommended: true`)
- **Expected Indicators:** `BRAND_IMPERSONATION`, `HIGH_RISK_TLD`

---

### TC-008-D: Bonus Real-World Raw-IP + Double Extension URL (URLhaus Pattern)
- **Submitted Input:**
```text
http://89.23.113.52:81/invoice124.pdf.url
```
- **Expected Detected Type:** `URL`
- **Expected Risk Level:** `HIGH` (`>= 65/100`)
- **Expected Escalation Tag:** `Escalate to AI` (`escalation_recommended: true`)
- **Expected Indicators:** `RAW_IP_HOSTNAME`, `MISSING_HTTPS`, `SUSPICIOUS_PORT`, `RISKY_FILE_EXTENSION`

---

### TC-008-CONTROL: Benign Genuine Australian Domain Allowlist Controls
All three genuine Australian URLs below must return **`0/100` (`LOW` risk, `Resolved Locally`, `escalation_recommended: false`)** with zero warning signs:
1. `https://www.commbank.com.au/`
2. `https://my.gov.au/`
3. `https://www.service.nsw.gov.au/`

---

### NEG-008: URL Mode Negative Validation Checks
All three inputs below must be rejected locally (HTTP 422) without creating a scan record:
1. **Phone number:** `"0412 345 678"`
2. **Plain sentence:** `"Hello this is not a link"`
3. **Exceeds 2,000-character URL mode limit:** `"https://example.com/" + ("a" * 2000)`