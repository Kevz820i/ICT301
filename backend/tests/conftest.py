import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db
from app.main import create_app
from app import models
from app.config import settings


@pytest.fixture(autouse=True)
def auth_key(monkeypatch):
    monkeypatch.setattr(settings, "totp_encryption_key", Fernet.generate_key().decode("ascii"))


@pytest.fixture
def client(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'test.db'}", connect_args={"check_same_thread": False})
    TestingSession = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    Base.metadata.create_all(engine)

    def override_get_db():
        with TestingSession() as session:
            yield session

    application = create_app()
    application.dependency_overrides[get_db] = override_get_db
    application.state.testing_session = TestingSession
    with TestClient(application, client=("127.0.0.1", 50000)) as test_client:
        yield test_client
    Base.metadata.drop_all(engine)
    engine.dispose()