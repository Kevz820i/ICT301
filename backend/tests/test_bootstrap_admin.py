import pytest
from sqlalchemy.exc import IntegrityError

from app.bootstrap_admin import create_first_administrator
from app.models import SecurityAuditLog, User
from app.security import verify_password


def test_bootstrap_creates_only_one_administrator(client):
    with client.app.state.testing_session() as db:
        create_first_administrator(db, name="Admin Person", email="Admin@example.com", password="Correct horse battery1!")
        admin = db.query(User).one()
        assert admin.role == "admin"
        assert admin.email == "admin@example.com"
        assert verify_password("Correct horse battery1!", admin.password_hash)
        assert db.query(SecurityAuditLog).filter_by(event_type="initial_administrator_created").count() == 1
        with pytest.raises(IntegrityError):
            create_first_administrator(db, name="Other Admin", email="other@example.com", password="Correct horse battery1!")
        assert db.query(User).count() == 1
