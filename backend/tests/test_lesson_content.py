import pytest

from app.learning_centre_content import (
    LessonValidationError,
    estimate_reading_time,
    sanitize_lesson_body,
)


def test_sanitizes_scripts_events_and_unsafe_urls():
    body = (
        '<h2 onclick="alert(1)">Safe title</h2>'
        '<p>Hello <strong>world</strong><script>alert("x")</script></p>'
        '<a href="javascript:alert(1)">Bad link</a>'
        '<a href="https://example.com">Good link</a>'
    )

    result = sanitize_lesson_body(body)

    assert "<script" not in result.casefold()
    assert "onclick" not in result.casefold()
    assert "javascript:" not in result.casefold()
    assert "<strong>world</strong>" in result
    assert 'href="https://example.com"' in result


def test_removes_active_markup_and_rejects_images_without_alt_text():
    with pytest.raises(LessonValidationError, match="alternative text"):
        sanitize_lesson_body('<img src="https://example.com/pic.png">')

    result = sanitize_lesson_body(
        '<img src="https://example.com/pic.png" alt="A safe example">'
    )
    assert 'alt="A safe example"' in result


def test_reading_time_is_200_words_per_minute_with_minimum_one():
    short_body = "<p>Short lesson.</p>"
    assert estimate_reading_time(short_body) == 1

    long_body = "<p>" + ("word " * 401).strip() + "</p>"
    assert estimate_reading_time(long_body) == 3
