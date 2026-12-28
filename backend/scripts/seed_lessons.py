"""Create the default Cybersecurity Learning Centre categories and lessons."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.learning_centre_content import estimate_reading_time, sanitize_lesson_body
from app.models import Lesson, LessonCategory


CATEGORIES = [
    ("Email scams", "email-scams"),
    ("Fake websites", "fake-websites"),
    ("Passwords and two-step verification", "passwords-and-two-step"),
    ("Text and phone scams", "text-and-phone-scams"),
    ("Social media", "social-media"),
]


LESSONS = [
    {
        "slug": "how-to-check-a-web-address",
        "title": "How to spot a fake web address",
        "category_slug": "fake-websites",
        "summary": "Check domains, spelling, and the secure connection before entering information.",
        "tags": ["look-alike-domain", "brand-impersonation", "suspicious-domain", "disguised-link", "fake-web-address"],
        "body": """
        <h2>Look at the real domain</h2>
        <p>A website address can look convincing at first. Read the domain from right to left and focus on the name just before the final part. In <strong>bank.example.com</strong>, for example, the domain is example.com. An address that puts bank in an earlier subdomain does not prove that the page belongs to that bank.</p>
        <p>Check for replaced letters, extra words, unusual endings, or many punctuation marks. A company will normally use a familiar spelling and a small set of official domains.</p>
        <h2>Use the connection bar carefully</h2>
        <p>A padlock is useful for confirming that a connection is encrypted, but it does not prove that a seller or organisation is trustworthy. Anyone can place a lock on a page they control.</p>
        <h2>Take a pause before you enter details</h2>
        <ul><li>Type the organisation's address into your browser instead of following a link.</li><li>Compare the address with a message or invoice you already trust.</li><li>Do not type a password or card number after pressure to act quickly.</li></ul>
        <p>If you are unsure, close the page and contact the organisation using a number or address you already have.</p>
        """,
    },
    {
        "slug": "spot-a-fake-invoice",
        "title": "How to spot a fake invoice",
        "category_slug": "email-scams",
        "summary": "Check payment changes, sender details, attachments, and unusual urgency.",
        "tags": ["fake-invoice", "payment-request", "invoice-scam", "sender-mismatch", "urgency-language", "threat-language"],
        "body": """
        <h2>Verify before you pay</h2>
        <p>A fake invoice often looks genuine. The scammer may copy a real logo or repeat details from a legitimate business. The strongest warning is a request that is out of the ordinary.</p>
        <p>Check whether the invoice is familiar, whether the amount matches the purchase, and whether bank details have changed. Do not reply to the invoice sender to confirm a change. Use a known supplier number or the organisation's official website.</p>
        <h2>Look for mismatched details</h2>
        <ul><li>Check the sender address, not only the display name.</li><li>Confirm that the invoice number and purchase order exist.</li><li>Do not open unexpected documents or enable editing in them.</li></ul>
        <p>Ask someone else to review a large or urgent payment. A second person can notice a changed account or a small but important difference.</p>
        <h2>If something feels wrong</h2>
        <p>Stop the payment and contact the supplier through a trusted channel. If you already paid, tell your bank or card provider promptly and keep the message available for investigation.</p>
        """,
    },
    {
        "slug": "use-a-password-manager",
        "title": "A plain-English guide to password managers",
        "category_slug": "passwords-and-two-step",
        "summary": "Use unique passwords and store them safely with a trusted password manager.",
        "tags": ["password-manager", "password-security", "credential-request"],
        "body": """
        <h2>Why unique passwords matter</h2>
        <p>Reusing one password lets a thief who learns it try that same password elsewhere. A password manager creates and saves a different password for each account, so a breach at one service does not expose every login.</p>
        <h2>Choose a strong master password</h2>
        <p>The master password protects the manager itself. Make it long and memorable, but do not reuse a password you have used elsewhere. Add two-step verification to the password-manager account if that option is available.</p>
        <h2>Recover safely</h2>
        <ul><li>Save recovery codes in a secure offline place.</li><li>Keep a trusted backup of the account recovery settings.</li><li>Update your browser and password-manager app.</li></ul>
        <p>Use only the browser extension or app from the provider's official store. Do not enter the master password into an unexpected browser prompt or follow a password reset link from a stranger.</p>
        <h2>Remove old accounts</h2>
        <p>Delete accounts you no longer use, then review weak or repeated passwords in the manager. Change important passwords first, especially email, banking, and work accounts.</p>
        """,
    },
    {
        "slug": "two-step-verification-basics",
        "title": "How two-step verification protects you",
        "category_slug": "passwords-and-two-step",
        "summary": "Turn on a second login check and keep recovery codes safe.",
        "tags": ["two-step", "authenticator", "credential-request"],
        "body": """
        <h2>A second check reduces takeover risk</h2>
        <p>Two-step verification asks for more than a password. Even if a thief learns the password, they must also complete the second check. This is especially important for email, banking, social media, and work accounts.</p>
        <h2>Prefer an authenticator app</h2>
        <p>An authenticator app creates short codes on your device. It may be safer than a text message because a text can be redirected in a phone-number takeover. Security keys are another strong option for accounts that support them.</p>
        <h2>Protect recovery codes</h2>
        <p>When you enable two-step verification, save the recovery codes in a secure place. Do not store them beside the device that is the second step. Test whether you can find the recovery instructions before you lose access.</p>
        <h2>Question unexpected prompts</h2>
        <p>If an authenticator prompt appears while you are not signing in, do not approve it. Deny it and change the account password. Unusual prompts can mean somebody already knows the password.</p>
        """,
    },
    {
        "slug": "spot-a-qr-code-scam",
        "title": "How to recognise QR code scams",
        "category_slug": "text-and-phone-scams",
        "summary": "Inspect QR code destinations and avoid payment or login requests made under pressure.",
        "tags": ["qr-code-scam", "look-alike-domain", "disguised-link"],
        "body": """
        <h2>QR codes hide destinations</h2>
        <p>A QR code is a shortcut to a website or app. It does not show you where it goes until you scan it. A sticker or printed code can also cover an original code, especially on a public notice or payment terminal.</p>
        <h2>Pause after scanning</h2>
        <ul><li>Read the full web address before tapping or signing in.</li><li>Check the destination for the organisation's real domain.</li><li>Do not enter a password or payment information immediately.</li></ul>
        <h2>Use trusted alternatives</h2>
        <p>Open an account through an app or bookmark you already use. For a payment, visit the organisation's official page or call a known number. For a package or parking notice, check the details on the official service rather than assuming the code is genuine.</p>
        <h2>Report suspicious codes</h2>
        <p>Tell the venue or organisation about a suspicious replacement sticker. If you entered details or paid money, contact the account provider promptly and explain what happened.</p>
        """,
    },
]


def seed_learning_centre(db: Session) -> dict[str, int]:
    category_counts = 0
    lesson_counts = 0

    for name, slug in CATEGORIES:
        category = db.scalar(select(LessonCategory).where(LessonCategory.slug == slug))
        if category is None:
            db.add(LessonCategory(name=name, slug=slug))
            category_counts += 1
    db.flush()

    for item in LESSONS:
        existing = db.scalar(select(Lesson).where(Lesson.slug == item["slug"]))
        if existing is not None:
            continue
        category = db.scalar(
            select(LessonCategory).where(LessonCategory.slug == item["category_slug"])
        )
        if category is None:
            continue
        body = sanitize_lesson_body(item["body"])
        db.add(
            Lesson(
                slug=item["slug"],
                title=item["title"],
                category_id=category.id,
                summary=item["summary"],
                body_sanitised=body,
                status="PUBLISHED",
                tags=item["tags"],
                reading_time_mins=max(3, estimate_reading_time(body)),
            )
        )
        lesson_counts += 1
    db.commit()
    return {"categories_created": category_counts, "lessons_created": lesson_counts}


def main() -> None:
    with SessionLocal() as db:
        print(seed_learning_centre(db))


if __name__ == "__main__":
    main()
