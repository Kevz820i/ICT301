import asyncio
import os
from collections.abc import AsyncIterator, Iterator

import asyncpg
import httpx
import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import text

BASE_DATABASE_URL = os.environ["DATABASE_URL"]
TEST_DATABASE_NAME = "ict301_test"
os.environ["DATABASE_URL"] = BASE_DATABASE_URL.rsplit("/", 1)[0] + f"/{TEST_DATABASE_NAME}"

from app.db import SessionLocal  # noqa: E402
from app.main import app  # noqa: E402

ALEMBIC_INI = os.path.join(os.path.dirname(__file__), "..", "alembic.ini")


async def _ensure_test_database() -> None:
    conn = await asyncpg.connect(BASE_DATABASE_URL.replace("postgresql+asyncpg://", "postgresql://"))
    try:
        exists = await conn.fetchval("SELECT 1 FROM pg_database WHERE datname = $1", TEST_DATABASE_NAME)
        if not exists:
            await conn.execute(f'CREATE DATABASE "{TEST_DATABASE_NAME}"')
    finally:
        await conn.close()


@pytest.fixture(scope="session", autouse=True)
def migrated_database() -> Iterator[None]:
    asyncio.run(_ensure_test_database())
    command.upgrade(Config(ALEMBIC_INI), "head")
    yield


@pytest.fixture(autouse=True)
async def clean_tables() -> AsyncIterator[None]:
    async with SessionLocal() as session:
        await session.execute(text("TRUNCATE security_audit_logs, users RESTART IDENTITY CASCADE"))
        await session.commit()
    yield


@pytest.fixture
async def client() -> AsyncIterator[httpx.AsyncClient]:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as http_client:
        yield http_client
