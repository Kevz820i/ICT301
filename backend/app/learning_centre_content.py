from html.parser import HTMLParser
from math import ceil

import bleach


ALLOWED_TAGS = frozenset(
    {
        "p",
        "br",
        "strong",
        "em",
        "b",
        "i",
        "ul",
        "ol",
        "li",
        "blockquote",
        "h2",
        "h3",
        "code",
        "pre",
        "a",
        "img",
    }
)
ALLOWED_ATTRIBUTES = {
    "a": ["href", "title"],
    "img": ["src", "alt", "title"],
}
ALLOWED_PROTOCOLS = frozenset({"http", "https"})


class LessonValidationError(ValueError):
    pass


def _attributes_for_tag(tag: str, name: str, value: str) -> bool:
    if name in {"class", "id", "style"} or name.startswith("on"):
        return False
    if tag == "a":
        return name in {"href", "title"}
    if tag == "img":
        if name == "alt":
            return bool(value.strip())
        return name in {"src", "title"}
    return False


class _LessonImageAltParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.missing_alt = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.casefold() != "img":
            return
        alt = dict(attrs).get("alt")
        if alt is None or not alt.strip():
            self.missing_alt = True


def sanitize_lesson_body(body: str) -> str:
    if not isinstance(body, str):
        raise LessonValidationError("Lesson body must be text.")

    cleaner = bleach.Cleaner(
        tags=ALLOWED_TAGS,
        attributes=_attributes_for_tag,
        protocols=ALLOWED_PROTOCOLS,
        strip=True,
    )
    sanitised = cleaner.clean(body)

    if "<img" in sanitised.lower():
        parser = _LessonImageAltParser()
        parser.feed(sanitised)
        if parser.missing_alt:
            raise LessonValidationError("Lesson images must include alternative text.")

    return sanitised


class _VisibleTextParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []

    def handle_data(self, data: str) -> None:
        if data.strip():
            self.parts.append(data)


def estimate_reading_time(body_sanitised: str) -> int:
    parser = _VisibleTextParser()
    parser.feed(body_sanitised)
    words = sum(len(part.split()) for part in parser.parts)
    return max(1, ceil(words / 200))

