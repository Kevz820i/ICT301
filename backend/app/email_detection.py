from dataclasses import dataclass
from difflib import SequenceMatcher
from email.parser import Parser
from email.policy import default
from email.utils import parseaddr
from html.parser import HTMLParser
import ipaddress
import re
from typing import Literal
from urllib.parse import urlsplit


WarningSign = Literal[
    "URGENCY_LANGUAGE",
    "THREAT_LANGUAGE",
    "CREDENTIAL_REQUEST",
    "PAYMENT_REQUEST",
    "DISGUISED_LINK",
    "LOOKALIKE_DOMAIN",
    "SHORTENED_URL",
    "SENDER_ADDRESS_MISMATCH",
    "DISPLAY_NAME_DOMAIN_MISMATCH",
    "REPLY_TO_MISMATCH",
    "BRAND_IMPERSONATION",
]
RiskLevel = Literal["Low risk", "Medium risk", "High risk"]

SIGNAL_WEIGHTS = {
    "urgency": 15,
    "credential_request": 35,
    "payment_request": 30,
    "disguised_link": 30,
    "lookalike_domain": 35,
    "shortened_url": 20,
    "brand_impersonation": 20,
    "raw_ip_address": 35,
    "high_risk_domain_suffix": 20,
    "excessive_subdomains": 15,
    "url_at_obfuscation": 35,
    "missing_https": 10,
    "sender_address_mismatch": 20,
    "display_name_domain_mismatch": 20,
    "reply_to_mismatch": 30,
}
LOOKALIKE_SIMILARITY_THRESHOLD = 0.8
BRAND_DOMAINS = ("amazon.com", "apple.com", "google.com", "microsoft.com", "paypal.com")
HIGH_RISK_DOMAIN_SUFFIXES = frozenset(
    {"click", "country", "gq", "loan", "party", "review", "stream", "tk", "top", "work", "xyz", "zip"}
)
_URL_SIGNAL_KEYS: dict[WarningSign, str] = {
    "LOOKALIKE_DOMAIN": "lookalike_domain",
    "BRAND_IMPERSONATION": "brand_impersonation",
    "DISGUISED_LINK": "disguised_link",
    "SHORTENED_URL": "shortened_url",
    "RAW_IP_ADDRESS": "raw_ip_address",
    "HIGH_RISK_DOMAIN_SUFFIX": "high_risk_domain_suffix",
    "EXCESSIVE_SUBDOMAINS": "excessive_subdomains",
    "URL_AT_OBFUSCATION": "url_at_obfuscation",
    "MISSING_HTTPS": "missing_https",
}
_SENDER_SIGNAL_KEYS: dict[WarningSign, str] = {
    "LOOKALIKE_DOMAIN": "lookalike_domain",
    "SENDER_ADDRESS_MISMATCH": "sender_address_mismatch",
    "DISPLAY_NAME_DOMAIN_MISMATCH": "display_name_domain_mismatch",
    "REPLY_TO_MISMATCH": "reply_to_mismatch",
    "BRAND_IMPERSONATION": "brand_impersonation",
}
SHORTENER_DOMAINS = (
    "bit.ly",
    "buff.ly",
    "cutt.ly",
    "goo.gl",
    "is.gd",
    "ow.ly",
    "rb.gy",
    "rebrand.ly",
    "tiny.cc",
    "tinyurl.com",
    "t.co",
)

_URGENCY_PATTERNS = (
    re.compile(
        r"\b(?:urgent|immediately|act\s+now|as\s+soon\s+as\s+possible|within\s+\d+\s+(?:minutes?|hours?|days?)|"
        r"expires?\s+(?:today|soon)|deadline\s+today|limited[- ]time)\b",
        re.IGNORECASE,
    ),
)
_THREAT_PATTERNS = (
    re.compile(
        r"\b(?:account|access|service)\s+(?:will\s+be|may\s+be|has\s+been|is)\s+"
        r"(?:suspended|locked|disabled|closed|terminated)\b",
        re.IGNORECASE,
    ),
    re.compile(r"\b(?:legal action|fine|penalty|lose access|permanently disabled)\b", re.IGNORECASE),
)
_CREDENTIAL_REQUEST = re.compile(
    r"\b(?:enter|provide|send|share|confirm|submit|reply\s+with|verify)\b"
    r"[^.!?\n]{0,40}\b(?:password|passcode|login credentials|sign[- ]in code|verification code|"
    r"authentication code|one[- ]time code|security code)\b",
    re.IGNORECASE,
)
_CREDENTIAL_REQUEST_REVERSED = re.compile(
    r"\b(?:password|passcode|login credentials|sign[- ]in code|verification code|authentication code|"
    r"one[- ]time code|security code)\b[^.!?\n]{0,40}\b(?:required|needed|send|provide|enter)\b",
    re.IGNORECASE,
)
_PAYMENT_REQUEST = re.compile(
    r"\b(?:pay|send|wire|transfer|purchase|buy|provide|submit|make)\b"
    r"[^.!?\n]{0,40}\b(?:money|payment(?: details)?|funds|gift cards?|bank details|wire transfer)\b",
    re.IGNORECASE,
)
_PAYMENT_REQUEST_REVERSED = re.compile(
    r"\b(?:money|payment(?: details)?|funds|gift cards?|bank details|wire transfer)\b"
    r"[^.!?\n]{0,40}\b(?:due|required|requested|send|pay|provide|transfer)\b",
    re.IGNORECASE,
)
_URL = re.compile(r"\b(?:https?://|www\.)[^\s<>\"'`]+", re.IGNORECASE)
_MARKDOWN_LINK = re.compile(r"(?<!!)\[([^\]\n]+)\]\(\s*<?([^\s)>]+)>?\s*\)")
_DISPLAYED_DOMAIN = re.compile(
    r"(?:https?://)?(?:www\.)?((?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63})",
    re.IGNORECASE,
)

_EXPLANATIONS: dict[str, str] = {
    "URGENCY_LANGUAGE": "The message pressures you to act quickly.",
    "THREAT_LANGUAGE": "The message threatens a loss, penalty, or account restriction.",
    "CREDENTIAL_REQUEST": "The message asks for a password or authentication code.",
    "PAYMENT_REQUEST": "The message requests money, payment details, or gift cards.",
    "DISGUISED_LINK": "The visible link text points to a different destination than the link.",
    "LOOKALIKE_DOMAIN": "The sender domain resembles a known organization's domain.",
    "SHORTENED_URL": "The message contains a shortened URL that hides its destination.",
    "SENDER_ADDRESS_MISMATCH": "The sender address does not fit the claimed sender.",
    "DISPLAY_NAME_DOMAIN_MISMATCH": "The sender's display name and address domain do not match.",
    "REPLY_TO_MISMATCH": "The reply-to address differs suspiciously from the sender address.",
    "BRAND_IMPERSONATION": "The sender appears to imitate a known brand.",
    "RAW_IP_ADDRESS": "The address uses a numeric network address instead of a domain name.",
    "HIGH_RISK_DOMAIN_SUFFIX": "The domain uses a suffix commonly associated with abuse.",
    "EXCESSIVE_SUBDOMAINS": "The domain has an unusually long chain of subdomains.",
    "URL_AT_OBFUSCATION": "An at-sign may obscure the address's actual destination.",
    "MISSING_HTTPS": "The URL does not use an HTTPS connection.",
}


@dataclass(frozen=True)
class DetectionFinding:
    warning_sign: WarningSign
    explanation: str


@dataclass(frozen=True)
class DetectionResult:
    score: int
    risk_level: RiskLevel
    findings: tuple[DetectionFinding, ...]


class _AnchorParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[tuple[str, str]] = []
        self._href: str | None = None
        self._text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() == "a" and self._href is None:
            attributes = dict(attrs)
            if attributes.get("href"):
                self._href = attributes["href"]
                self._text = []

    def handle_data(self, data: str) -> None:
        if self._href is not None:
            self._text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "a" and self._href is not None:
            self.links.append(("".join(self._text).strip(), self._href))
            self._href = None
            self._text = []


def risk_level_for_score(score: int) -> RiskLevel:
    if not 0 <= score <= 100:
        raise ValueError("score must be between 0 and 100")
    if score < 30:
        return "Low risk"
    if score < 70:
        return "Medium risk"
    return "High risk"


def analyze_email(email_text: str) -> DetectionResult:
    """Analyze pasted content using local rules only; parsed URLs are never opened."""
    findings: list[DetectionFinding] = []
    score = 0

    urgency = any(pattern.search(email_text) for pattern in _URGENCY_PATTERNS)
    threat = any(pattern.search(email_text) for pattern in _THREAT_PATTERNS)
    if urgency or threat:
        score += SIGNAL_WEIGHTS["urgency"]
        if urgency:
            findings.append(_finding("URGENCY_LANGUAGE"))
        if threat:
            findings.append(_finding("THREAT_LANGUAGE"))

    if _CREDENTIAL_REQUEST.search(email_text) or _CREDENTIAL_REQUEST_REVERSED.search(email_text):
        score += SIGNAL_WEIGHTS["credential_request"]
        findings.append(_finding("CREDENTIAL_REQUEST"))

    if _PAYMENT_REQUEST.search(email_text) or _PAYMENT_REQUEST_REVERSED.search(email_text):
        score += SIGNAL_WEIGHTS["payment_request"]
        findings.append(_finding("PAYMENT_REQUEST"))

    links = _extract_links(email_text)
    if _has_disguised_link(links):
        score += SIGNAL_WEIGHTS["disguised_link"]
        findings.append(_finding("DISGUISED_LINK"))

    if _has_lookalike_sender_domain(email_text):
        score += SIGNAL_WEIGHTS["lookalike_domain"]
        findings.append(_finding("LOOKALIKE_DOMAIN"))

    if any(_is_shortened_url(destination) for _, destination in links) or any(
        _is_shortened_url(match.group(0).rstrip(".,;:!?)]}")) for match in _URL.finditer(email_text)
    ):
        score += SIGNAL_WEIGHTS["shortened_url"]
        findings.append(_finding("SHORTENED_URL"))

    score = min(score, 100)
    return DetectionResult(score, risk_level_for_score(score), tuple(findings))


def _finding(warning_sign: WarningSign) -> DetectionFinding:
    return DetectionFinding(warning_sign, _EXPLANATIONS[warning_sign])


def _extract_links(email_text: str) -> list[tuple[str, str]]:
    parser = _AnchorParser()
    parser.feed(email_text)
    links = list(parser.links)
    links.extend((label.strip(), destination) for label, destination in _MARKDOWN_LINK.findall(email_text))
    links.extend(("", match.group(0).rstrip(".,;:!?)]}")) for match in _URL.finditer(email_text))
    return links


def _has_disguised_link(links: list[tuple[str, str]]) -> bool:
    for visible_text, destination in links:
        displayed = _DISPLAYED_DOMAIN.search(visible_text)
        if displayed is None:
            continue
        displayed_host = _normalize_host(displayed.group(1))
        destination_host = _normalize_host(destination)
        if displayed_host and destination_host and displayed_host != destination_host:
            return True
    return False


def _has_lookalike_sender_domain(email_text: str) -> bool:
    message = Parser(policy=default).parsestr(email_text, headersonly=True)
    sender_address = parseaddr(str(message.get("From", "")))[1]
    sender_domain = _email_domain(sender_address)
    return sender_domain is not None and _is_lookalike_domain(sender_domain)


def analyze_sender_details(
    sender_address: str,
    display_name: str | None = None,
    reply_to: str | None = None,
) -> DetectionResult:
    """Analyze sender details using the same local brand rules as email checks."""
    sender_domain = _email_domain(sender_address)
    if sender_domain is None:
        raise ValueError("sender address is invalid")

    findings: list[DetectionFinding] = []

    def add(warning_sign: WarningSign) -> None:
        if all(finding.warning_sign != warning_sign for finding in findings):
            findings.append(_finding(warning_sign))

    if _is_lookalike_domain(sender_domain):
        add("LOOKALIKE_DOMAIN")

    claimed_brands = _brands_in_display_name(display_name or "")
    if any(not _domain_matches_brand(sender_domain, brand) for brand in claimed_brands):
        add("SENDER_ADDRESS_MISMATCH")
        add("DISPLAY_NAME_DOMAIN_MISMATCH")
        add("BRAND_IMPERSONATION")

    if reply_to:
        reply_domain = _email_domain(reply_to)
        if reply_domain is None:
            raise ValueError("reply-to address is invalid")
        if not _same_sender_organization(sender_domain, reply_domain):
            add("REPLY_TO_MISMATCH")

    return _result_for_findings(findings, _SENDER_SIGNAL_KEYS)


def analyze_url_or_domain(value: str, input_type: Literal["url", "domain"]) -> DetectionResult:
    """Analyze a URL or bare domain locally without resolving or opening it."""
    if input_type not in ("url", "domain"):
        raise ValueError("input type must be url or domain")

    candidate = value.strip() if input_type == "url" else f"//{value.strip()}"
    try:
        parts = urlsplit(candidate)
        raw_host = parts.hostname
    except ValueError as error:
        raise ValueError("URL or domain is invalid") from error

    host = _normalize_hostname(raw_host) if raw_host else None
    if host is None:
        raise ValueError("URL or domain is invalid")

    findings: list[DetectionFinding] = []

    def add(warning_sign: WarningSign) -> None:
        if all(finding.warning_sign != warning_sign for finding in findings):
            findings.append(_finding(warning_sign))

    if _is_lookalike_domain(host):
        add("LOOKALIKE_DOMAIN")
    if _is_brand_impersonation_domain(host):
        add("BRAND_IMPERSONATION")

    if "@" in parts.netloc:
        add("URL_AT_OBFUSCATION")
        apparent_host = parts.netloc.rsplit("@", maxsplit=1)[0]
        if "." in apparent_host and _normalize_host(apparent_host) != host:
            add("DISGUISED_LINK")

    if _is_shortened_url(host):
        add("SHORTENED_URL")

    is_ip_address = _is_ip_address(host)
    if is_ip_address:
        add("RAW_IP_ADDRESS")
    else:
        labels = host.split(".")
        if labels[-1] in HIGH_RISK_DOMAIN_SUFFIXES:
            add("HIGH_RISK_DOMAIN_SUFFIX")
        if len(labels) > 5:
            add("EXCESSIVE_SUBDOMAINS")

    if input_type == "url" and parts.scheme.casefold() != "https":
        add("MISSING_HTTPS")

    return _result_for_findings(findings, _URL_SIGNAL_KEYS)


def _result_for_findings(
    findings: list[DetectionFinding],
    signal_keys: dict[WarningSign, str],
) -> DetectionResult:
    score = min(sum(SIGNAL_WEIGHTS[signal_keys[f.warning_sign]] for f in findings), 100)
    return DetectionResult(score, risk_level_for_score(score), tuple(findings))


def _email_domain(value: str) -> str | None:
    address = parseaddr(value)[1]
    if not address or address.count("@") != 1:
        return None
    local_part, domain = address.rsplit("@", 1)
    if not local_part or not domain:
        return None
    return _normalize_host(domain)


def _brands_in_display_name(display_name: str) -> tuple[str, ...]:
    normalized_name = re.sub(r"[^a-z0-9]+", " ", display_name.casefold())
    return tuple(
        brand
        for brand in BRAND_DOMAINS
        if re.search(rf"\b{re.escape(brand.split('.', maxsplit=1)[0])}\b", normalized_name)
    )


def _domain_matches_brand(domain: str, brand: str) -> bool:
    return domain == brand or domain.endswith(f".{brand}")


def _is_brand_impersonation_domain(domain: str) -> bool:
    if any(_domain_matches_brand(domain, brand) for brand in BRAND_DOMAINS):
        return False
    labels = domain.split(".")[:-1]
    if _is_lookalike_domain(domain):
        return True
    return any(
        brand.split(".", maxsplit=1)[0] in label
        for brand in BRAND_DOMAINS
        for label in labels
    )


def _same_sender_organization(sender_domain: str, reply_domain: str) -> bool:
    if (
        sender_domain == reply_domain
        or sender_domain.endswith(f".{reply_domain}")
        or reply_domain.endswith(f".{sender_domain}")
    ):
        return True
    sender_brand = next((brand for brand in BRAND_DOMAINS if _domain_matches_brand(sender_domain, brand)), None)
    reply_brand = next((brand for brand in BRAND_DOMAINS if _domain_matches_brand(reply_domain, brand)), None)
    return sender_brand is not None and sender_brand == reply_brand


def _is_lookalike_domain(sender_domain: str) -> bool:
    if any(_domain_matches_brand(sender_domain, brand) for brand in BRAND_DOMAINS):
        return False
    labels = sender_domain.split(".")
    if len(labels) < 2:
        return False
    candidate_label = labels[-2]
    return any(
        SequenceMatcher(None, candidate_label, brand.split(".", maxsplit=1)[0]).ratio()
        >= LOOKALIKE_SIMILARITY_THRESHOLD
        for brand in BRAND_DOMAINS
    )


def _is_shortened_url(value: str) -> bool:
    host = _normalize_host(value)
    return host is not None and any(host == domain or host.endswith(f".{domain}") for domain in SHORTENER_DOMAINS)


def _is_ip_address(host: str) -> bool:
    try:
        ipaddress.ip_address(host)
        return True
    except ValueError:
        return False


def _normalize_host(value: str) -> str | None:
    value = value.strip().strip("<>")
    if not value:
        return None
    candidate = value if "://" in value else f"//{value}"
    try:
        host = urlsplit(candidate).hostname
    except ValueError:
        return None
    if host is None:
        return None
    return _normalize_hostname(host)


def _normalize_hostname(host: str) -> str | None:
    try:
        return ipaddress.ip_address(host).compressed.lower().rstrip(".")
    except ValueError:
        pass
    try:
        return host.encode("idna").decode("ascii").lower().rstrip(".")
    except UnicodeError:
        return None
