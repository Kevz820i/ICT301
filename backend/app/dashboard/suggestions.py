from collections.abc import Iterable


WARNING_SIGN_TO_LESSON_TAGS: dict[str, tuple[str, ...]] = {
    "URGENCY_LANGUAGE": ("urgency-language",),
    "THREAT_LANGUAGE": ("urgency-language",),
    "CREDENTIAL_REQUEST": ("credential-request",),
    "PAYMENT_REQUEST": ("fake-invoice",),
    "DISGUISED_LINK": ("disguised-link",),
    "LOOKALIKE_DOMAIN": ("look-alike-domain",),
    "SHORTENED_URL": ("disguised-link",),
    "SENDER_ADDRESS_MISMATCH": ("sender-mismatch",),
    "DISPLAY_NAME_DOMAIN_MISMATCH": ("sender-mismatch",),
    "REPLY_TO_MISMATCH": ("sender-mismatch",),
    "BRAND_IMPERSONATION": ("look-alike-domain",),
    "RAW_IP_ADDRESS": ("suspicious-domain",),
    "HIGH_RISK_DOMAIN_SUFFIX": ("suspicious-domain",),
    "EXCESSIVE_SUBDOMAINS": ("suspicious-domain",),
    "URL_AT_OBFUSCATION": ("disguised-link",),
    "MISSING_HTTPS": ("disguised-link",),
}


def lesson_tags_for_warning_signs(warning_signs: Iterable[str]) -> tuple[str, ...]:
    tags: list[str] = []
    for warning_sign in warning_signs:
        for tag in WARNING_SIGN_TO_LESSON_TAGS.get(warning_sign, ()):
            if tag not in tags:
                tags.append(tag)
    return tuple(tags)


def lesson_links_for_result(db, user_id: int, warning_signs: Iterable[str]) -> list[dict[str, object]]:
    from sqlalchemy import select

    from app.models import Lesson, LessonRead

    wanted_tags = set(lesson_tags_for_warning_signs(warning_signs))
    if not wanted_tags:
        return []
    lessons = db.scalars(
        select(Lesson)
        .where(Lesson.status == "PUBLISHED")
        .order_by(Lesson.id)
    ).all()
    read_ids = set(
        db.scalars(
            select(LessonRead.lesson_id).where(LessonRead.user_id == user_id)
        ).all()
    )
    links: list[dict[str, object]] = []
    for lesson in lessons:
        if wanted_tags.intersection(set(lesson.tags or [])):
            links.append(
                {
                    "id": lesson.id,
                    "title": lesson.title,
                    "slug": lesson.slug,
                    "link": f"/learning-centre/lessons/{lesson.id}",
                    "read": lesson.id in read_ids,
                }
            )
    return links[:4]
