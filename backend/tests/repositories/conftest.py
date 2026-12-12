from collections.abc import AsyncIterator, Iterator
from pathlib import Path

import asyncpg
import pytest
from alembic.config import Config
from testcontainers.community.postgres import PostgresContainer

from alembic import command
from repositories.message_repository import MessageRepository

ALEMBIC_INI = Path(__file__).parents[2] / "alembic.ini"
POSTGRES_IMAGE = "postgres:16"  # keep in sync with docker-compose

# MakeTopic = Callable[..., Awaitable[UUID]]


@pytest.fixture(scope="session")
def pg_url() -> Iterator[str]:
    """Start one Postgres container per test session, migrate it to head,
    and yield a plain postgresql:// URL usable by asyncpg."""
    with PostgresContainer(POSTGRES_IMAGE) as pg:
        alembic_url = pg.get_connection_url()  # postgresql+psycopg2://
        asyncpg_url = pg.get_connection_url(driver=None)  # postgresql://

        # env.py reads DATABASE_URL and overrides the ini, so this is what
        # points alembic at the container (and away from any dev DB).
        with pytest.MonkeyPatch.context() as mp:
            mp.setenv("DATABASE_URL", alembic_url)
            command.upgrade(Config(str(ALEMBIC_INI)), "head")

        yield asyncpg_url


@pytest.fixture
async def conn(pg_url: str) -> AsyncIterator[asyncpg.Connection]:
    """A connection inside a transaction that is rolled back after each test."""
    conn = await asyncpg.connect(pg_url)
    tx = conn.transaction()
    await tx.start()
    try:
        yield conn
    finally:
        await tx.rollback()
        await conn.close()


@pytest.fixture
def message_repo(conn: asyncpg.Connection) -> MessageRepository:
    return MessageRepository(conn)


# @pytest.fixture
# def make_topic(conn: asyncpg.Connection) -> MakeTopic:
#     """Insert a topic row (for the messages FK) and return its id."""

#     async def _make(title: str = "Test topic") -> UUID:
#         return await conn.fetchval(
#             "INSERT INTO topic (title) VALUES ($1) RETURNING id", title
#         )

#     return _make
