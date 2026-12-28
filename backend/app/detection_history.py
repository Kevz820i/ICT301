from email.parser import Parser
from email.policy import default
from email.utils import parseaddr
from urllib.parse import urlsplit

from app.email_detection import DetectionResult


def bounded_subject_preview(email_text: str) -> str | None:
    message = Parser(policy=default).parsestr(email_text, headersonly=True)
    subject = str(message.get("Subject", "")).strip()
    return subject[:80] if subject else None


def bounded_sender_preview(email_text: str) -> str | None:
    message = Parser(policy=default).parsestr(email_text, headersonly=True)
    sender = parseaddr(str(message.get("From", "")))[1].strip()
    return sender[:254] if sender else None


def bounded_address_preview(value: str, input_type: str) -> str:
    if input_type == "sender":
        return value[:200]
    if input_type == "domain":
        return value.strip().lower()[:200]
    if input_type != "url":
        return ""
    parts = urlsplit(value.strip())
    host = (parts.hostname or "").casefold()
    if parts.port:
        host = f"{host}:{parts.port}"
    path = (parts.path or "").strip("/")
    path = path[:80].strip("/")
    preview = f"{host}/{path}" if path else host
    return preview[:200]


def rule_result_metadata(analysis: DetectionResult) -> dict[str, object]:
    findings = [
        {
            "warning_sign": finding.warning_sign,
            "explanation": finding.explanation,
        }
        for finding in analysis.findings
    ]
    advice = {
        "Low risk": "Keep the check in context. Review the message for signs of impersonation and do not share sensitive details.",
        "Medium risk": "Pause before acting. Verify the sender or address through a separate trusted channel.",
        "High risk": "Do not reply, pay, or share credentials. Verify the request using a trusted contact method.",
    }[analysis.risk_level]
    return {
        "findings": findings,
        "advice": advice,
        "sources": ["Rule-based check"],
        "ai_completed": False,
    }
