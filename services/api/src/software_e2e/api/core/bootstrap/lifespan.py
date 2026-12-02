from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import TypedDict

from fastapi import FastAPI

from software_e2e.libs.core.settings import get_common_settings
from software_e2e.libs.infra.resources import Resources, open_resources


class LifespanState(TypedDict):
    resources: Resources


@asynccontextmanager
async def lifespan(_main_app: FastAPI) -> AsyncIterator[LifespanState]:
    """
    Startup and shutdown event handler for the "main" fastapi app.
    Lifespan only runs once for the main app. Sub-apps don't own/run their own lifespan even if lifespan is passed.
    The yielded state is copied into every request, mounted sub-apps included, as `request.state`
    (read it through `core.dependencies`).
    """
    async with open_resources(get_common_settings()) as resources:
        yield {"resources": resources}
