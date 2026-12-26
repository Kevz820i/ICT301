"""Create the first administrator from a trusted local shell."""

import getpass

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.audit import record_security_event
from app.database import SessionLocal
from app.models import InitialAdministrator, User
from app.schemas import RegistrationRequest
from app.security import hash_password


def create_first_administrator(db: Session, *, name: str, email: str, password: str) -> None:
    payload = RegistrationRequest(name=name, email=email, password=password)
    try:
        db.add(InitialAdministrator(id=1))
        db.flush()
        if db.scalar(select(User.id).where(User.role == "admin").limit(1)) is not None:
            raise ValueError("An administrator already exists.")
        if db.scalar(select(User.id).where(User.email == str(payload.email).lower())) is not None:
            raise ValueError("That email address is already registered.")
        user = User(name=payload.name, email=str(payload.email).lower(), password_hash=hash_password(payload.password), role="admin")
        db.add(user)
        db.flush()
        record_security_event(db, "initial_administrator_created", "success", user_id=user.id)
        db.commit()
    except (IntegrityError, ValueError):
        db.rollback()
        raise


def main() -> None:
    name = input("Full name: ")
    email = input("Email address: ")
    password = getpass.getpass("Password: ")
    confirmation = getpass.getpass("Confirm password: ")
    if password != confirmation:
        raise SystemExit("Passwords do not match.")
    try:
        with SessionLocal() as db:
            create_first_administrator(db, name=name, email=email, password=password)
    except ValidationError:
        raise SystemExit("Invalid name, email, or password; check the registration password requirements.") from None
    except IntegrityError:
        raise SystemExit("The first administrator has already been established or the email is already in use.") from None
    except ValueError as exc:
        raise SystemExit(str(exc)) from None
    print("Administrator created. Enroll in two-step verification at sign-in.")


if __name__ == "__main__":
    main()
