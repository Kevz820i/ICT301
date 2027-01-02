# URL Fraud Indicators & Genuine Australian Domain Allowlist

**Purpose:** Ready-to-use threat-intelligence constants and matching logic for `url_scanner.py` and the email rule engine. Compiled from Spamhaus Domain Reputation Updates (2026), Cybercrime Information Center TLD Phishing Reports (May–July 2026), Scamwatch (National Anti-Scam Centre), ATO Scam Alerts, Phriendly Phishing, PhishTank, and URLhaus (abuse.ch).

---

## 1. High-Risk & Frequently Abused TLDs (2025–2026 Threat Data)

Do **not** blindly flag `.com`, `.net`, `.org`, or `.com.au` by TLD alone (they are high-volume legitimate zones; judge them via brand impersonation and structural cues). Flag the following low-cost, high-abuse TLDs directly:

```python
# Tier 1: High-abuse gTLDs & ccTLDs (+25 weight in url_scanner.py)
HIGH_RISK_TLDS = {
    ".xyz", ".top", ".icu", ".cfd", ".sbs", ".click", ".info",
    ".bond", ".vip", ".cc", ".cyou", ".help", ".xin", ".win",
    ".tk", ".gq", ".ml", ".ga", ".cf", ".pw", ".buzz", ".lat",
    ".cam", ".mom", ".garden", ".quest", ".rest", ".bid",
}

# Tier 2: Elevated-scrutiny gTLDs (+10 weight when paired with other cues or brand keywords)
ELEVATED_RISK_TLDS = {
    ".shop", ".online", ".site", ".live", ".pro", ".club",
    ".store", ".support", ".center", ".digital", ".services",
}
```

---

## 2. Known URL Shorteners (Opaque Destination Risk)

Shortened links hide the true destination. Never follow/expand them; flag them statically (`+25` weight):

```python
URL_SHORTENERS = {
    "bit.ly", "tinyurl.com", "t.co", "rb.gy", "ow.ly",
    "is.gd", "cutt.ly", "shorturl.at", "rebrand.ly", "buff.ly",
    "tiny.cc", "soo.gd", "s.id", "v.gd", "bl.ink", "lnkd.in",
}
```

---

## 3. Structural & Lexical Fraud Patterns (From PhishTank & URLhaus)

| Indicator Code | Weight | Pattern / Condition | Real-World Example Pattern |
| :--- | :---: | :--- | :--- |
| `URL_AT_OBFUSCATION` | +35 | `@` present inside URL authority (`http://legit.com@evil.xyz`) | `http://mygov.gov.au@login.mygov-portal.xyz` |
| `RAW_IP_HOSTNAME` | +35 | IPv4 (`^\d{1,3}(\.\d{1,3}){3}$`) or IPv6 literal as host | `http://89.23.113.52:81/invoice124.pdf.url` |
| `RISKY_FILE_EXTENSION` | +25 | Path ends with executable/script/double extension | `.pdf.exe`, `.doc.exe`, `.url`, `.scr`, `.bat`, `.vbs`, `.js`, `.apk`, `.iso` |
| `PUNYCODE_HOMOGRAPH` | +25 | Hostname contains `xn--` (IDN homograph spoofing) | `https://xn--pypal-4ve.com` |
| `EXCESSIVE_SUBDOMAINS` | +15 | Hostname has `>= 4` dot-separated labels (excluding standard `www.` + `.com.au`/`.gov.au` 4-label legit domains) | `login.verify-account.mygov-portal.xyz` |
| `MISSING_HTTPS` | +15 | Full URL starts with `http://` | `http://allegro.daspiko.click` |
| `SUSPICIOUS_PORT` | +15 | Explicit port other than `:80` or `:443` | `http://62.133.61.43:81/Downloads/...` |
| `EXCESSIVE_URL_LENGTH` | +10 | URL length `> 100` characters (obfuscated redirect/query chains) | Long tracking/base64 credential lures |
| `FREE_HOSTING_LURE` | +15 | Brand keyword placed on abused free-hosting subdomain (`netlify.app`, `pages.dev`, `vercel.app`, `web.app`, `firebaseapp.com`, `github.io`, `weebly.com`, `blogspot.com`) | `https://login-connectips.netlify.app/` |
| `PHISHING_PATH_KEYWORDS` | +10 | Path/query contains `verify-identity`, `verify-refund`, `confirm-card`, `update-bank`, `settle-balance`, `redelivery`, `account-suspended`, `login`, `signin`, `webscr` on a non-allowlisted domain | `/au/verify-refund`, `/nsw/settle-balance` |

---

## 4. Genuine Major Australian Business & Government Domains (Allowlist)

Use this mapping so the detector knows what **genuine** Australian government portals, banks, toll/delivery providers, and major global services look like—both to **avoid false positives** on authentic links and to **flag brand impersonation** whenever a brand keyword appears on an unofficial domain.

```python
# Maps brand aliases/keywords -> set of official registrable root domains
PROTECTED_BRAND_DOMAINS = {
    # --- Australian Federal & State Government ---
    "mygov": {"my.gov.au", "servicesaustralia.gov.au"},
    "myid": {"myid.gov.au", "ato.gov.au", "my.gov.au"},
    "ato": {"ato.gov.au", "my.gov.au"},
    "taxation": {"ato.gov.au"},
    "servicesaustralia": {"servicesaustralia.gov.au", "my.gov.au"},
    "centrelink": {"servicesaustralia.gov.au", "my.gov.au"},
    "medicare": {"servicesaustralia.gov.au", "my.gov.au", "health.gov.au"},
    "servicensw": {"service.nsw.gov.au", "nsw.gov.au"},
    "service-nsw": {"service.nsw.gov.au", "nsw.gov.au"},
    "scamwatch": {"scamwatch.gov.au", "accc.gov.au"},
    "afp": {"afp.gov.au"},
    "gov-au": {"gov.au"},  # Hyphenated 'gov-au' is NEVER an official Australian govt domain

    # --- Major Australian Banks ---
    "commbank": {"commbank.com.au"},
    "commonwealthbank": {"commbank.com.au"},
    "netbank": {"commbank.com.au"},
    "anz": {"anz.com.au", "anz.com"},
    "westpac": {"westpac.com.au"},
    "nab": {"nab.com.au"},
    "macquarie": {"macquarie.com.au", "macquarie.com"},
    "bendigobank": {"bendigobank.com.au"},
    "suncorp": {"suncorp.com.au"},
    "stgeorge": {"stgeorge.com.au"},
    "bankwest": {"bankwest.com.au"},
    "ing": {"ing.com.au"},

    # --- Australian Delivery, Tolls & Telecommunications ---
    "auspost": {"auspost.com.au"},
    "australiapost": {"auspost.com.au"},
    "linkt": {"linkt.com.au"},
    "etoll": {"myetoll.transport.nsw.gov.au", "transport.nsw.gov.au", "service.nsw.gov.au"},
    "telstra": {"telstra.com.au", "telstra.com"},
    "optus": {"optus.com.au"},
    "vodafone": {"vodafone.com.au"},
    "nbnco": {"nbnco.com.au"},

    # --- Commonly Impersonated Global Tech / Commerce Brands ---
    "microsoft": {"microsoft.com", "office.com", "live.com", "microsoftonline.com", "outlook.com"},
    "office365": {"microsoft.com", "office.com", "microsoftonline.com"},
    "apple": {"apple.com", "icloud.com"},
    "amazon": {"amazon.com.au", "amazon.com"},
    "paypal": {"paypal.com", "paypal.com.au"},
    "google": {"google.com", "google.com.au", "accounts.google.com"},
    "dhl": {"dhl.com", "dhl.com.au"},
    "fedex": {"fedex.com"},
}

# Trusted Australian multi-part public suffixes (handle properly when extracting root domain)
AU_SECOND_LEVEL_SUFFIXES = {
    ".com.au", ".net.au", ".org.au", ".edu.au", ".gov.au", ".asn.au", ".id.au",
    ".nsw.gov.au", ".vic.gov.au", ".qld.gov.au", ".wa.gov.au", ".sa.gov.au",
    ".tas.gov.au", ".act.gov.au", ".nt.gov.au",
}
```

---

## 5. Exact Brand-Impersonation & Allowlist Matching Rules

To prevent false positives on legitimate sites while reliably catching look-alikes:

1. **Extract the true host cleanly:**
   - If the input is a `URL` containing `@` in the authority (e.g., `http://mygov.gov.au@login.mygov-portal.xyz`), everything **after** `@` is the real destination host (`login.mygov-portal.xyz`). Everything before `@` is deceptive userinfo -> immediately flag `URL_AT_OBFUSCATION` AND evaluate the real host (`login.mygov-portal.xyz`).
   - If the input is a `SENDER` (`ato-refunds@gov-au-portal.info`), extract the domain after `@` (`gov-au-portal.info`) AND inspect the local part (`ato-refunds`) for brand keywords.
2. **Normalise Australian multi-part suffixes:**
   - `www.commbank.com.au` -> root domain `commbank.com.au` (matches `commbank` allowlist -> **GENUINE**, score `0`).
   - `www.service.nsw.gov.au` -> matches `service.nsw.gov.au` (matches `servicensw` allowlist -> **GENUINE**, score `0`).
   - `my.gov.au` -> matches `my.gov.au` -> **GENUINE**, score `0`.
   - Any domain genuinely ending in `.gov.au` (e.g., `*.gov.au`) is an official Australian government domain (do NOT flag `EXCESSIVE_SUBDOMAINS` on legitimate 4-label `.nsw.gov.au` addresses like `www.service.nsw.gov.au`).
3. **Detect Brand Impersonation:**
   - Check if any key in `PROTECTED_BRAND_DOMAINS` (ignoring hyphens/spaces, e.g. `my-gov` -> `mygov`, `commonwealth-bank` -> `commonwealthbank`, `gov-au` -> `gov-au`) appears in the inspected hostname, sender local-part, or email sender/subject.
   - If it matches a brand key AND the inspected domain does **not** end with (or equal) one of that brand's official allowlisted domains -> trigger `BRAND_IMPERSONATION` (`+30` in URL mode / `+25` in Email mode).
   - **Examples that MUST trigger `BRAND_IMPERSONATION`:**
     - `myato-portal.xyz` (contains `ato`, not `ato.gov.au`)
     - `commonwealthbank-alerts.xyz` (contains `commonwealthbank`, not `commbank.com.au`)
     - `ato-refunds@gov-au-portal.info` (contains `ato` and `gov-au`, not `ato.gov.au`)
     - `no-reply@microsoft-365-alerts.info` (contains `microsoft`, not `microsoft.com`)
     - `login.verify-account.mygov-portal.xyz` (contains `mygov`, not `my.gov.au`)
