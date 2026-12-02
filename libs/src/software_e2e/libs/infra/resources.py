"""Process-wide connections (MySQL engine, Redis client) and their lifecycle.

Each service's composition root opens them once, with `open_resources`: the
API in its lifespan, the worker in its entry point.
"""

import asyncio
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from dataclasses import dataclass

from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from software_e2e.libs.core.logging import get_app_logger
from software_e2e.libs.core.settings import CommonSettings
from software_e2e.libs.infra.cache.client import create_redis, ping_redis
from software_e2e.libs.infra.db.engine import (
    create_db_engine,
    create_session_maker,
    ping_db,
)

logger = get_app_logger()


@dataclass(frozen=True)
class Resources:
    db_engine: AsyncEngine
    session_maker: async_sessionmaker[AsyncSession]
    redis: Redis

    async def check_health(self, timeout: float = 2.0) -> dict[str, bool]:
        """Ping every dependency concurrently, each within `timeout` seconds.

        Returns `{"mysql": bool, "redis": bool}`. Failures are logged with
        their exception, never raised.
        """
        checks: dict[str, Callable[[], Awaitable[None]]] = {
            "mysql": lambda: ping_db(self.db_engine),
            "redis": lambda: ping_redis(self.redis),
        }

        async def run(check: Callable[[], Awaitable[None]]) -> None:
            async with asyncio.timeout(timeout):
                await check()

        results = await asyncio.gather(
            *(run(check) for check in checks.values()), return_exceptions=True
        )
        health: dict[str, bool] = {}
        for name, result in zip(checks, results, strict=True):
            if isinstance(result, BaseException):
                logger.warning("%s health check failed", name, exc_info=result)
            health[name] = result is None
        return health


@asynccontextmanager
async def open_resources(settings: CommonSettings) -> AsyncIterator[Resources]:
    """Create the engine and Redis client, and close both on exit.

    Nothing connects here; a dependency that is down shows up in
    `Resources.check_health`, not as a startup failure.
    """
    db_engine = create_db_engine(settings)
    redis = create_redis(settings)
    try:
        yield Resources(
            db_engine=db_engine,
            session_maker=create_session_maker(db_engine),
            redis=redis,
        )
    finally:
        try:
            await db_engine.dispose()
        finally:
            await redis.aclose()
