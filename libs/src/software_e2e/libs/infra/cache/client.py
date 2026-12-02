"""Async Redis client, built from `CommonSettings` (`REDIS_*`).

One client (and connection pool) per process, shared by caching, locks, rate
limits and sessions; keep each use under its own key prefix. A broker library
may open its own pool from the same settings.
"""

from redis.asyncio import Redis

from software_e2e.libs.core.settings import CommonSettings


def create_redis(settings: CommonSettings) -> Redis:
    """Create the client. It connects lazily; `aclose()` also closes its pool.

    Responses are decoded to `str` (`decode_responses=True`).
    """
    password = settings.REDIS_PASSWORD
    return Redis(
        host=settings.REDIS_HOST,
        port=settings.REDIS_PORT,
        db=settings.REDIS_DB,
        password=password.get_secret_value() if password else None,
        max_connections=settings.REDIS_MAX_CONNECTIONS,
        socket_timeout=settings.REDIS_SOCKET_TIMEOUT,
        socket_connect_timeout=settings.REDIS_SOCKET_TIMEOUT,
        decode_responses=True,
    )


async def ping_redis(client: Redis) -> None:
    """Send `PING`; raises if Redis is unreachable."""
    await client.ping()
