from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import LessonCategory, Quiz, QuizOption, QuizQuestion


QUIZZES = [
    {
        "slug": "email-scams-basics",
        "title": "Spot email scams",
        "category_slug": "email-scams",
        "questions": [
            ("A surprising invoice asks you to pay immediately. What is safest?", "TRUE_FALSE", "Pause and verify with a known supplier channel.", True),
            ("Which sender detail deserves the closest check?", "MULTIPLE_CHOICE", "The full address, not only the display name.", "Invoice number", "Logo colour"),
            ("A message says your account will close unless you act now.", "TRUE_FALSE", "Urgency is a warning sign; verify through an official route.", True),
            ("A reply-to address differs from the sender address.", "TRUE_FALSE", "The mismatch may hide who will receive your reply.", True),
            ("Which attachment action is safest?", "MULTIPLE_CHOICE", "Verify an unexpected attachment with the sender through a known channel.", "Open it immediately", "Forward it to colleagues"),
        ],
    },
    {
        "slug": "fake-websites-basics",
        "title": "Spot fake websites",
        "category_slug": "fake-websites",
        "questions": [
            ("A padlock alone proves a website is trustworthy.", "TRUE_FALSE", "A padlock shows encryption, not that the organisation is genuine.", False),
            ("Which address is part of example.com?", "MULTIPLE_CHOICE", "bank.example.com", "example.com.security-check.test"),
            ("What is the safest way to visit a bank?", "MULTIPLE_CHOICE", "Type the known address or use a trusted bookmark.", "Use a QR code in an unexpected message"),
            ("A page asks for a password after a QR code scan.", "TRUE_FALSE", "Pause and verify the destination before entering credentials.", True),
            ("A fake address uses misspelled words or extra domains.", "TRUE_FALSE", "Read the real domain carefully and compare it with a trusted address.", True),
        ],
    },
]


def seed_quizzes(db: Session) -> dict[str, int]:
    created = 0
    for quiz_data in QUIZZES:
        if db.scalar(select(Quiz).where(Quiz.slug == quiz_data["slug"])) is not None:
            continue
        category = db.scalar(
            select(LessonCategory).where(
                LessonCategory.slug == quiz_data["category_slug"]
            )
        )
        if category is None:
            continue
        quiz = Quiz(
            slug=quiz_data["slug"],
            title=quiz_data["title"],
            category_id=category.id,
            status="PUBLISHED",
        )
        db.add(quiz)
        db.flush()
        for index, question_data in enumerate(quiz_data["questions"], start=1):
            question_text, question_type, explanation, *options = question_data
            question = QuizQuestion(
                quiz_id=quiz.id,
                display_order=index,
                question_type=question_type,
                question_text=question_text,
                explanation=explanation,
            )
            db.add(question)
            db.flush()
            if question_type == "TRUE_FALSE":
                option_values = [("True", bool(options[0]) if options else False), ("False", not bool(options[0]) if options else True)]
            else:
                option_values = [(options[0], True)]
                option_values.extend((text, False) for text in options[1:])
            for option_index, (option_text, is_correct) in enumerate(option_values, start=1):
                db.add(
                    QuizOption(
                        question_id=question.id,
                        display_order=option_index,
                        option_text=option_text,
                        is_correct=is_correct,
                    )
                )
        created += 1
    db.commit()
    return {"quizzes_created": created}


def main() -> None:
    with SessionLocal() as db:
        print(seed_quizzes(db))


if __name__ == "__main__":
    main()
