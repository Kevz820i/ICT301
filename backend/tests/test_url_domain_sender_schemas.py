import pytest
from pydantic import TypeAdapter, ValidationError

from app.schemas import (
    MAX_URL_DOMAIN_SENDER_INPUT_CHARS,
    DomainCheckRequest,
    SenderCheckRequest,
    URLCheckRequest,
    URLDomainSenderCheckRequest,
)


CHECK_REQUEST_ADAPTER = TypeAdapter(URLDomainSenderCheckRequest)


@pytest.mark.parametrize(
    ("payload", "expected_type"),
    [
        ({"input_type": "url", "value": "https://example.com/path"}, URLCheckRequest),
        ({"input_type": "domain", "value": "example.com"}, DomainCheckRequest),
        (
            {
                "input_type": "sender",
                "sender_address": "alice@example.com",
                "display_name": "Example Support",
                "reply_to": "reply@example.com",
            },
            SenderCheckRequest,
        ),
    ],
)
def test_discriminated_request_accepts_each_supported_input_type(payload, expected_type):
    assert isinstance(CHECK_REQUEST_ADAPTER.validate_python(payload), expected_type)


@pytest.mark.parametrize(
    "payload",
    [
        {"input_type": "url", "value": "Please call me at 1234567890"},
        {"input_type": "url", "value": "javascript:alert(1)"},
        {"input_type": "url", "value": "https:///missing-host"},
        {"input_type": "url", "value": "https://example.com:99999"},
        {"input_type": "domain", "value": "call 1234567890"},
        {"input_type": "domain", "value": "https://example.com"},
        {"input_type": "domain", "value": "example.com/path"},
        {"input_type": "sender", "sender_address": "not-an-email"},
    ],
)
def test_malformed_values_are_rejected(payload):
    with pytest.raises(ValidationError):
        CHECK_REQUEST_ADAPTER.validate_python(payload)


def test_active_markup_and_script_content_are_removed_before_url_validation():
    request = CHECK_REQUEST_ADAPTER.validate_python(
        {
            "input_type": "url",
            "value": (
                "<script>alert('not executed')</script>"
                "<a href='https://attacker.example' onclick='run()'>https://example.com/path</a>"
            ),
        }
    )

    assert isinstance(request, URLCheckRequest)
    assert request.value == "https://example.com/path"


def test_sender_fields_are_sanitized_and_blank_optional_values_are_removed():
    request = CHECK_REQUEST_ADAPTER.validate_python(
        {
            "input_type": "sender",
            "sender_address": "<b>alice@example.com</b>",
            "display_name": "<img src=x onerror=run()>Example Support",
            "reply_to": " ",
        }
    )

    assert isinstance(request, SenderCheckRequest)
    assert request.sender_address == "alice@example.com"
    assert request.display_name == "Example Support"
    assert request.reply_to is None


def test_total_character_limit_accepts_exact_boundary():
    display_name_length = MAX_URL_DOMAIN_SENDER_INPUT_CHARS - len("a@b.co")

    request = CHECK_REQUEST_ADAPTER.validate_python(
        {
            "input_type": "sender",
            "sender_address": "a@b.co",
            "display_name": "x" * display_name_length,
        }
    )

    assert isinstance(request, SenderCheckRequest)
    assert len(request.sender_address) + len(request.display_name) == MAX_URL_DOMAIN_SENDER_INPUT_CHARS


def test_total_character_limit_rejects_one_character_over():
    display_name_length = MAX_URL_DOMAIN_SENDER_INPUT_CHARS - len("a@b.co") + 1

    with pytest.raises(ValidationError, match="2,000 characters or fewer"):
        CHECK_REQUEST_ADAPTER.validate_python(
            {
                "input_type": "sender",
                "sender_address": "a@b.co",
                "display_name": "x" * display_name_length,
            }
        )
