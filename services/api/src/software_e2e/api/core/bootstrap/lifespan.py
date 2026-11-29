from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI


@asynccontextmanager
async def lifespan(_main_app: FastAPI) -> AsyncIterator[None]:
    """
    Startup and shutdown event handler for the "main" fastapi app.
    Lifespan only runs once for the main app. Sub-apps don't own/run their own lifespan even if lifespan is passed.
    """
    yield
