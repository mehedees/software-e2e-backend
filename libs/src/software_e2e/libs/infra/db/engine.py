"""Async MySQL engine and sessions, built from `CommonSettings` (`MYSQL_*`).

The engine and session maker are created once per process by
`software_e2e.libs.infra.resources.open_resources`, not at import time.
"""

from sqlalchemy import URL, text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from software_e2e.libs.core.settings import CommonSettings

_DRIVER = "mysql+aiomysql"


def database_url(settings: CommonSettings) -> URL:
    """Build the SQLAlchemy URL. `URL.create` escapes the password, so any
    character is safe; never format the URL into a string yourself."""
    return URL.create(
        _DRIVER,
        username=settings.MYSQL_USER,
        password=settings.MYSQL_PASSWORD.get_secret_value(),
        host=settings.MYSQL_HOST,
        port=settings.MYSQL_PORT,
        database=settings.MYSQL_DATABASE,
        query={"charset": "utf8mb4"},
    )


def create_db_engine(settings: CommonSettings) -> AsyncEngine:
    """Create the pooled engine. It connects lazily, on first use.

    `pool_pre_ping` replaces connections MySQL closed while idle. SQL is
    logged through the `sqlalchemy.engine` logger, not `echo`.
    """
    return create_async_engine(
        database_url(settings),
        pool_pre_ping=True,
        pool_size=settings.MYSQL_POOL_SIZE,
        max_overflow=settings.MYSQL_MAX_OVERFLOW,
        pool_recycle=settings.MYSQL_POOL_RECYCLE,
        pool_timeout=settings.MYSQL_POOL_TIMEOUT,
    )


def create_session_maker(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    """Session factory. Objects stay usable after commit (`expire_on_commit=False`),
    which async code needs to avoid implicit lazy loads."""
    return async_sessionmaker(engine, expire_on_commit=False)


async def ping_db(engine: AsyncEngine) -> None:
    """Run `SELECT 1`; raises if MySQL is unreachable."""
    async with engine.connect() as connection:
        await connection.execute(text("SELECT 1"))
