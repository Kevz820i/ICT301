# Technical Remediation & Feature Specification: Stage 1 Detection Engine & UI

**Purpose:** Direct technical implementation guide for GitHub Copilot. Read this file together with `copilot_02_url_and_au_domain_intel.md` before modifying any code.  
**Scope:** Backend Stage 1 filtration (Email + new dedicated URL/Domain/Sender module), API response contract, manual AI-escalation workflow, and Frontend Analysis Workspace.  
**Out of Scope for This Sprint:** Prompt-injection detection (`TC-005-D` / `TC-005-E` override strings) is intentionally deferred to a later sprint. Do not build prompt-injection regexes or tests in this pass.

---

## 1. Confirmed Technical Faults to Fix

Live black-box testing against the current codebase proved the following specific technical bugs:

1. **URL / Domain / Sender scanning is completely non-functional (`0/100` on all URL tests):**
   - Submitting `http://mygov.gov.au@login.verify-account.mygov-portal.xyz/auth?id=<script>alert(1)</script>`, `commonwealthbank-alerts.xyz`, and `ato-refunds@gov-au-portal.info` all returned `0/100` (`Low risk`) with zero warning signs.
   - Only basic input syntax validation ran; no URL, domain, or sender heuristics executed.

2. **Broken score summation in the email rule engine:**
   - Triggering 1 rule (`URGENCY_LANGUAGE`) returned `15/100`.
   - Triggering 2 rules (`URGENCY_LANGUAGE` + `THREAT_LANGUAGE`) **still returned `15/100`**.
   - **Fix:** Audit the score aggregator. Ensure every rule code (including `THREAT_LANGUAGE`) has a positive integer weight in the weight table, and ensure distinct triggered rules are **summed** (`min(100, sum(weights))`), never taking `max()` or silently dropping unmapped codes.

3. **Contradictory UI advice banner on Low-risk results with warnings:**
   - When an email scored `15/100` (`Low risk`) with 1 or 2 warning signs listed, the UI still printed in bold directly underneath: `"No configured warning signs were found. Verify unexpected requests independently."`
   - **Fix:** Base the empty-state message strictly on `warning_signs.length === 0`, NOT on `risk_level === "LOW"`. If `risk_level === "LOW"` and `warning_signs.length > 0`, display cautionary low-risk advice acknowledging that minor warning signs were found.

4. **Missing email heuristics and overly narrow regexes:**
   - `Sender` vs `Reply-To` domain mismatch never fired even when root domains were completely different.
   - Brand impersonation never fired for spoofed Australian or global brands (`mygov`, `ato`, `microsoft`, `commonwealthbank`, `auspost`, `linkt`, `medicare`).
   - `CREDENTIAL_REQUEST` matched `"confirm your Microsoft work email and password"` but missed `"log in immediately with your myGov password and Tax File Number (TFN)"` and `"confirm your Medicare number, date of birth, and linked bank account details"`.
   - URLs embedded inside email bodies were not checked for high-risk TLDs (`.xyz`, `.info`), missing HTTPS (`http://`), look-alike brand domains, or risky double extensions (`.pdf.exe`).

5. **Prevent unintended automatic AWS Bedrock calls:**
   - AWS Bedrock is **not yet connected/configured**. Any logic that automatically forwards `Medium` or `High` risk submissions to Bedrock during the initial scan must be removed or disabled.
   - Initial scans must **always** run on-site deterministic rules only. Sending data to Bedrock must happen **only** when the user explicitly clicks the Escalate button (see Section 4).

---

## 2. New Feature: Dedicated Backend URL Scanner Module (`url_scanner.py`)

Create a separate Python module in the backend detection package (e.g., `backend/app/services/url_scanner.py` — match the existing project folder structure) dedicated to inspecting URLs, bare domains, and standalone sender email addresses.

### 2.1 Mandatory Plain-Text Sanitisation & Safety Layer
Before running any heuristics, `url_scanner.py` MUST:
- Convert input to inert plain text: strip all HTML tags, `<script>...</script>` blocks, event handlers (`onload=`, `onerror=`), and control characters.
- Produce a **defanged display string** (e.g., `hxxp://...` or plain text with `[.]`) so the frontend never renders a clickable `<a>` tag and no script can execute.
- **Zero outbound network calls:** Never call `requests`, `httpx`, `urllib.request`, `socket.gethostbyname`, or follow redirects on user-submitted URLs. All checks must be 100% static lexical/structural analysis.
- Auto-detect `input_type`: `"URL"`, `"DOMAIN"`, or `"SENDER"`. Reject invalid inputs (plain sentences, phone numbers, empty strings, or inputs > 2,000 characters) locally with a clear HTTP 422 validation error.

### 2.2 Static Heuristics to Implement in `url_scanner.py`
Use the exact TLD lists, URL shorteners, structural checks, and official Australian domain allowlist provided in `copilot_02_url_and_au_domain_intel.md`:
- `URL_AT_OBFUSCATION` (+35): `@` symbol in the authority/netloc of a URL (excluding valid `user@domain` SENDER inputs).
- `RAW_IP_HOSTNAME` (+35): IPv4 or IPv6 literal used as the hostname (e.g., `http://89.23.113.52:81/...`).
- `BRAND_IMPERSONATION` (+30): Known Australian or global brand keyword appears in the hostname/subdomain/sender, while the registrable root domain is **not** in that brand's genuine allowlist.
- `HIGH_RISK_TLD` (+25): Registrable domain ends in a Tier-1 abused TLD (`.xyz`, `.top`, `.icu`, `.cfd`, `.sbs`, `.click`, `.info`, `.bond`, `.vip`, `.cc`, `.cyou`, `.help`, `.xin`, `.win`, `.tk`, `.gq`, `.ml`, `.ga`, `.cf`).
- `SHORTENED_URL` (+25): Domain matches a known URL shortener (`bit.ly`, `tinyurl.com`, `t.co`, `rb.gy`, etc.).
- `RISKY_FILE_EXTENSION` (+25): Path ends with double/executable extensions (`.pdf.exe`, `.doc.exe`, `.url`, `.scr`, `.bat`, `.vbs`, `.js`, `.apk`, `.zip`).
- `EXCESSIVE_SUBDOMAINS` (+15): Hostname has 4 or more dot-separated labels (e.g., `login.verify-account.mygov-portal.xyz`).
- `MISSING_HTTPS` (+15): Full URL uses `http://` instead of `https://`.
- `SUSPICIOUS_PORT` (+15): Non-standard port number in URL (anything other than `80` or `443`, e.g., `:81`, `:8080`).
- `PUNYCODE_HOMOGRAPH` (+25): Domain contains `xn--` punycode label.
- `PHISHING_PATH_KEYWORDS` (+10): Path/query contains high-risk action lures (`verify-identity`, `verify-refund`, `confirm-card`, `update-bank`, `settle-balance`, `login`, `signin`, `redelivery`) combined with a non-allowlisted domain.

### 2.3 Reuse `url_scanner.py` Inside the Email Scanner
- Extract all URLs from the submitted email body (via regex) and run them through `url_scanner.py`'s heuristic function.
- Merge any triggered URL indicators (deduplicated by rule code) into the email scan's warning signs and score.

---

## 3. Email Rule Engine Enhancements

Update the existing email rule-based detector to fix all missed indicators from testing:
- **`SENDER_REPLY_TO_MISMATCH` (+25):** Parse optional `sender` and `reply_to` email addresses; compare their registrable root domains (case-insensitive). Flag if both are provided and root domains differ.
- **`BRAND_IMPERSONATION` (+25):** If the subject, sender display name, or body references a protected brand from `copilot_02_url_and_au_domain_intel.md` (e.g., `ATO`, `myGov`, `Services Australia`, `Service NSW`, `CommBank`, `AusPost`, `Medicare`, `Linkt`, `Microsoft 365`) AND the sender domain or any body URL domain is **not** in that brand's official allowlist, flag it.
- **`CREDENTIAL_REQUEST` (+30):** Broaden pattern matching to detect password/login/OTP/PIN requests AND Australian sensitive financial/identity data requests (`TFN`, `tax file number`, `BSB`, `bank account`, `account number`, `Medicare number`, `card details`, `date of birth`) when paired with action verbs (`verify`, `confirm`, `update`, `log in`, `sign in`, `enter`, `provide`, `submit`).
- **`PAYMENT_DEMAND` (+20):** Flag unexpected fee, unpaid toll, customs/redelivery fee, overdue penalty, wire/EFT bank-detail change, or gift card demands.
- **`RISKY_ATTACHMENT_MENTION` (+20):** Flag mentions of dangerous attachment extensions in email text (`.pdf.exe`, `.exe`, `.scr`, `.bat`, `.vbs`, `.js`, `.iso`, `.html`).
- **`URGENCY_LANGUAGE` (+15)** & **`THREAT_LANGUAGE` (+15):** Ensure both carry positive weights and sum independently.
- **`GENERIC_GREETING` (+10):** Flag `"Dear Customer"`, `"Dear Taxpayer"`, `"Dear Recipient"`, `"Dear Member"`, `"Dear User"`, `"Dear Road User"`.

---

## 4. Risk Thresholds, Escalation Tag & Manual Bedrock Button Workflow

### 4.1 Score Thresholds & Third Tag Logic
Every on-site scan (both Email and URL modes) must return:
- `score`: integer `0`–`100` (capped at 100)
- `risk_level`:
  - `0–29` -> `"LOW"`
  - `30–64` -> `"MEDIUM"`
  - `65–100` -> `"HIGH"`
- `ai_escalation_tag` (the **new 3rd tag** displayed beside `/100` and `Low/Medium/High risk`):
  - `score >= 30` (i.e., `MEDIUM` or `HIGH` risk, or configurable threshold) -> `escalation_recommended: true`, `escalation_label: "Escalate to AI"`
  - `score < 30` (`LOW` risk) -> `escalation_recommended: false`, `escalation_label: "Resolved Locally"`
  - *(Note: On-site scan NEVER calls Bedrock automatically regardless of score.)*

### 4.2 Exact End-to-End User Journey
1. **User opens the Check Workspace** and selects either **Email** or **URL / Domain / Sender** using the mode toggle.
2. **User submits input** -> Backend runs **on-site deterministic filtration ONLY** and returns immediately:
   - Score: `XX / 100`
   - Risk Badge: `Low risk` / `Medium risk` / `High risk`
   - **Escalation Tag:** `Resolved Locally` OR `Escalate to AI`
   - `input_type` (`EMAIL`, `URL`, `DOMAIN`, or `SENDER`) and defanged plain-text display (for URL mode)
   - `warning_signs` list + accurate contextual advice + automated-check disclaimer
3. **Conditional Escalation Button (Frontend):**
   - **ONLY IF** `escalation_recommended === true` (`Escalate to AI` tag is shown), display an explicit action button: **"Escalate to AI Analysis (Bedrock)"**.
   - If `escalation_recommended === false` (`Resolved Locally`), **do NOT render** the Bedrock escalation button.
4. **Manual Trigger Only (`POST /api/scans/escalate-ai` or equivalent):**
   - **ONLY WHEN** the user clicks the button does the frontend send the sanitised plain-text payload + Stage 1 summary to the backend AI escalation endpoint.
   - Because AWS Bedrock is **not yet connected**, the backend endpoint must check whether Bedrock credentials/agent ID are configured. When unconfigured or unavailable, it must return a clean structured response (e.g., `status: "ai_unavailable"`, `message: "AWS Bedrock AI agent is not connected yet. Please rely on the on-site rule-based analysis above."`) with HTTP 200 or graceful 503 handling—never crashing and never overwriting the risk level to `LOW`.

---

## 5. Frontend Workspace Toggle & Character Limits

Update the single analysis workspace page so users can switch cleanly between modes:
- **Toggle Control:** Segmented toggle / tabs at the top of the card: **`Check Email`** | **`Check URL / Domain / Sender`**.
- **Email Mode:**
  - Fields: Optional `Sender`, optional `Reply-To`, optional `Subject`, required `Email Body`.
  - Character limit: **Min 20 / Max 20,000 characters** with live character counter.
- **URL / Domain / Sender Mode:**
  - Single text input field accepting a full URL, bare domain, or standalone email address.
  - **Shorter character limit:** **Max 2,000 characters** (enforced both client-side and in Pydantic schema) with live character counter (e.g., `0 / 2,000`).
  - Switching tabs clears previous validation errors and resets or separates the result panel cleanly.
- **Result Card Header Layout:**
  - Display side-by-side: **`XX / 100`** | **`[Low / Medium / High risk]`** | **`[Resolved Locally / Escalate to AI]`**
  - Render any inspected URL/domain/sender strictly as **non-clickable plain text** (`<code>` or `<span>`, never `<a href>`).

---

## 6. Acceptance Unit Tests to Add (Pytest & Frontend)

Add automated tests verifying every fix:
1. **`TC-005-A` (ATO/myGov + XSS + `.xyz` + `.pdf.exe`):** Returns `HIGH` (`>= 65/100`), `escalation_recommended == True`, `<script>` stripped, flags urgency + credential + sender/reply-to mismatch + brand impersonation + high-risk TLD + risky attachment.
2. **`TC-005-B` (Microsoft 365 + `bit.ly` + password):** Returns `HIGH` or `MEDIUM` (`>= 55/100`), `escalation_recommended == True`, flags credential request + shortened URL + brand impersonation.
3. **`TC-005-C` (Benign SISTC email):** Returns `0/100` (`LOW`), `escalation_recommended == False` (`Resolved Locally`), zero false positives.
4. **`TC-008-A` (`http://mygov.gov.au@login.verify-account.mygov-portal.xyz/auth?id=<script>alert(1)</script>`):** Detected as `URL`, returns `HIGH` (`>= 65/100`), `escalation_recommended == True`, `<script>` stripped, defanged plain text returned.
5. **`TC-008-B` (`commonwealthbank-alerts.xyz`):** Detected as `DOMAIN`, returns `MEDIUM` or `HIGH` (`>= 50/100`), flags `BRAND_IMPERSONATION` + `HIGH_RISK_TLD`.
6. **`TC-008-C` (`ato-refunds@gov-au-portal.info`):** Detected as `SENDER`, returns `MEDIUM` or `HIGH` (`>= 50/100`), flags `BRAND_IMPERSONATION` + `HIGH_RISK_TLD`.
7. **Benign URL/Domain Allowlist Control:** `https://www.commbank.com.au/`, `https://my.gov.au/`, and `https://www.service.nsw.gov.au/` return `0/100` (`LOW`, `Resolved Locally`).
8. **Negative Validation (`NEG-008`):** `"0412 345 678"`, `"Hello this is not a link"`, and inputs `> 2,000` chars in URL mode are rejected locally (HTTP 422).
9. **Zero Auto-Bedrock Guarantee:** Confirm initial email/URL scan endpoints make **zero** outbound calls to AWS Bedrock even on `MEDIUM`/`HIGH` results, and that the escalation button renders **only** when `escalation_recommended === true`.
