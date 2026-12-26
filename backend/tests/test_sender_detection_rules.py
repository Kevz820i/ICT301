import pytest

from app.email_detection import analyze_email, analyze_sender_details


def warning_signs(sender_address, display_name=None, reply_to=None):
    result = analyze_sender_details(sender_address, display_name, reply_to)
    return [finding.warning_sign for finding in result.findings]


def test_sender_brand_mismatch_uses_catalogue_names_and_shared_lookalike_rule():
    findings = warning_signs("security@micros0ft.com", "Microsoft Security")

    assert findings == [
        "LOOKALIKE_DOMAIN",
        "SENDER_ADDRESS_MISMATCH",
        "DISPLAY_NAME_DOMAIN_MISMATCH",
        "BRAND_IMPERSONATION",
    ]


def test_display_name_brand_claim_mismatch_is_flagged():
    findings = warning_signs("billing@attacker.example", "PayPal Support")

    assert findings == [
        "SENDER_ADDRESS_MISMATCH",
        "DISPLAY_NAME_DOMAIN_MISMATCH",
        "BRAND_IMPERSONATION",
    ]


def test_suspicious_reply_to_mismatch_is_flagged():
    assert warning_signs("billing@acme.example", "Acme Billing", "reply@other.example") == [
        "REPLY_TO_MISMATCH"
    ]


def test_matching_sender_brand_and_reply_domains_are_not_flagged():
    assert warning_signs("security@sub.microsoft.com", "Microsoft Security", "reply@microsoft.com") == []
    assert warning_signs("billing@acme.example", "Acme Billing", "reply@acme.example") == []


def test_invalid_sender_fields_are_rejected_without_echoing_values():
    with pytest.raises(ValueError, match="sender address is invalid"):
        analyze_sender_details("private-invalid-sender-value")


def test_existing_email_analysis_result_is_unchanged():
    result = analyze_email("From: Support <alert@micros0ft.com>\n\nPlease review this notice.")

    assert result.score == 35
    assert result.risk_level == "Medium risk"
    assert [finding.warning_sign for finding in result.findings] == ["LOOKALIKE_DOMAIN"]
