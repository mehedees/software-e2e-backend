"""FastAPI dependencies for the process-wide resources opened in the lifespan.

Use the `Annotated` aliases in endpoint signatures:

    async def create_user(session: DBSession, redis: RedisClient) -> ...:

`DBSession` is one session per request with no autocommit: call
`await session.commit()` (or use `async with session.begin():`). Anything not
committed is rolled back when the request ends.
"""

from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends, Request
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from software_e2e.libs.infra.resources import Resources


def get_resources(request: Request) -> Resources:
    return request.state.resources


async def get_db_session(request: Request) -> AsyncIterator[AsyncSession]:
    async with get_resources(request).session_maker() as session:
        yield session


def get_redis(request: Request) -> Redis:
    return get_resources(request).redis


AppResources = Annotated[Resources, Depends(get_resources)]
DBSession = Annotated[AsyncSession, Depends(get_db_session)]
RedisClient = Annotated[Redis, Depends(get_redis)]
