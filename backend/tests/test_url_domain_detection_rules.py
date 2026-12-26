import socket
import urllib.request

import pytest

from app.email_detection import _normalize_host, analyze_url_or_domain


@pytest.mark.parametrize(
    ("value", "input_type", "warning_sign", "expected_score"),
    [
        ("https://micros0ft.com/login", "url", "LOOKALIKE_DOMAIN", 55),
        ("https://paypal-support.example", "url", "BRAND_IMPERSONATION", 20),
        ("https://paypal.com@attacker.example", "url", "DISGUISED_LINK", 65),
        ("https://bit.ly/example", "url", "SHORTENED_URL", 20),
        ("https://192.0.2.10/login", "url", "RAW_IP_ADDRESS", 35),
        ("https://account.example.zip", "url", "HIGH_RISK_DOMAIN_SUFFIX", 20),
        ("https://a.b.c.d.e.example.com", "url", "EXCESSIVE_SUBDOMAINS", 15),
        ("https://paypal.com@attacker.example", "url", "URL_AT_OBFUSCATION", 65),
        ("http://service.example.com", "url", "MISSING_HTTPS", 10),
    ],
)
def test_url_rules_return_catalogue_names_and_fixed_weights(value, input_type, warning_sign, expected_score):
    result = analyze_url_or_domain(value, input_type)

    assert warning_sign in [finding.warning_sign for finding in result.findings]
    assert result.score == expected_score


@pytest.mark.parametrize(
    ("value", "input_type"),
    [
        ("https://account.microsoft.com/security", "url"),
        ("example.com", "domain"),
        ("mail.example.com", "domain"),
    ],
)
def test_common_secure_urls_and_domains_are_not_flagged(value, input_type):
    result = analyze_url_or_domain(value, input_type)

    assert result.score == 0
    assert result.risk_level == "Low risk"
    assert result.findings == ()


def test_url_rule_scores_preserve_low_medium_and_high_bands():
    low = analyze_url_or_domain("example.com", "domain")
    medium = analyze_url_or_domain("http://192.0.2.10", "url")
    high = analyze_url_or_domain("http://paypal.com@attacker.example", "url")

    assert (low.score, low.risk_level) == (0, "Low risk")
    assert (medium.score, medium.risk_level) == (45, "Medium risk")
    assert (high.score, high.risk_level) == (75, "High risk")


def test_idna_host_is_normalized_before_domain_rules():
    assert _normalize_host("https://bücher.example") == "xn--bcher-kva.example"

    result = analyze_url_or_domain("https://bücher.zip", "url")
    assert [finding.warning_sign for finding in result.findings] == ["HIGH_RISK_DOMAIN_SUFFIX"]


def test_url_analysis_never_performs_http_or_dns_lookups(monkeypatch):
    def fail_if_called(*args, **kwargs):
        raise AssertionError("URL and DNS lookups are not allowed")

    for name in ("create_connection", "getaddrinfo", "gethostbyname", "gethostbyname_ex"):
        monkeypatch.setattr(socket, name, fail_if_called)
    monkeypatch.setattr(urllib.request, "urlopen", fail_if_called)

    result = analyze_url_or_domain("https://bit.ly/example", "url")

    assert [finding.warning_sign for finding in result.findings] == ["SHORTENED_URL"]
