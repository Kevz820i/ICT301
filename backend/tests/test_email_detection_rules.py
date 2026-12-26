import socket
import urllib.request

import pytest

from app.email_detection import analyze_email, risk_level_for_score


@pytest.mark.parametrize(
    ("email_text", "warning_sign", "expected_score"),
    [
        ("Please act now; this offer expires today.", "URGENCY_LANGUAGE", 15),
        ("Your account will be suspended if you do not respond.", "THREAT_LANGUAGE", 15),
        ("Please enter your password to keep access.", "CREDENTIAL_REQUEST", 35),
        ("Please send payment to complete this request.", "PAYMENT_REQUEST", 30),
        ("[paypal.com](https://attacker.example/login)", "DISGUISED_LINK", 30),
        ("From: Support <alert@micros0ft.com>\n\nPlease review this notice.", "LOOKALIKE_DOMAIN", 35),
        ("Please review https://bit.ly/example", "SHORTENED_URL", 20),
    ],
)
def test_each_rule_returns_stable_warning_sign_and_weight(email_text, warning_sign, expected_score):
    result = analyze_email(email_text)

    assert result.score == expected_score
    assert warning_sign in [finding.warning_sign for finding in result.findings]


@pytest.mark.parametrize(
    ("score", "expected"),
    [
        (0, "Low risk"),
        (29, "Low risk"),
        (30, "Medium risk"),
        (69, "Medium risk"),
        (70, "High risk"),
        (100, "High risk"),
    ],
)
def test_risk_bands_include_exact_boundaries(score, expected):
    assert risk_level_for_score(score) == expected


@pytest.mark.parametrize("score", [-1, 101])
def test_risk_band_rejects_scores_outside_supported_range(score):
    with pytest.raises(ValueError, match="between 0 and 100"):
        risk_level_for_score(score)


def test_score_caps_at_100_and_counts_urgency_category_once():
    email_text = (
        "From: Microsoft <alert@micros0ft.com>\n\n"
        "Act now. Your account will be suspended. "
        "Please enter your password and send payment. "
        "[paypal.com](https://attacker.example/login) https://bit.ly/example"
    )

    result = analyze_email(email_text)

    assert result.score == 100
    assert result.risk_level == "High risk"
    assert [finding.warning_sign for finding in result.findings] == [
        "URGENCY_LANGUAGE",
        "THREAT_LANGUAGE",
        "CREDENTIAL_REQUEST",
        "PAYMENT_REQUEST",
        "DISGUISED_LINK",
        "LOOKALIKE_DOMAIN",
        "SHORTENED_URL",
    ]


def test_analysis_is_repeatable():
    email_text = "Please act now and enter your password at https://bit.ly/example."

    assert analyze_email(email_text) == analyze_email(email_text)


def test_urls_are_parsed_without_fetching(monkeypatch):
    def fail_if_called(*args, **kwargs):
        raise AssertionError("The rule engine must never make a network request")

    monkeypatch.setattr(urllib.request, "urlopen", fail_if_called)
    monkeypatch.setattr(socket, "create_connection", fail_if_called)

    result = analyze_email("Follow https://bit.ly/example for details.")

    assert [finding.warning_sign for finding in result.findings] == ["SHORTENED_URL"]
