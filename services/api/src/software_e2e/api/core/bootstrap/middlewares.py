from fastapi import FastAPI
from starlette.middleware.cors import CORSMiddleware

from software_e2e.api.core.middlewares.context import RequestContextMiddleware
from software_e2e.api.core.middlewares.request_id import (
    REQUEST_ID_HEADER,
    TRACE_ID_HEADER,
    RequestIDMiddleware,
)
from software_e2e.api.settings import APISettings


def register_middlewares(fastapi_app: FastAPI, settings: APISettings) -> None:
    """Add the global middlewares. Wraps the main app and sub-apps.

    `add_middleware` wraps the app, so the middleware added last is the
    outermost and runs first on each request. Add new middlewares above
    `RequestContextMiddleware` so it stays outermost and they can all read the
    request context.
    """
    fastapi_app.add_middleware(  # after RequestIDMiddleware, so CORS preflight responses still get ids
        CORSMiddleware,
        allow_origins=settings.CORS_ALLOW_ORIGINS,
        allow_methods=settings.CORS_ALLOW_METHODS,
        allow_headers=settings.CORS_ALLOW_HEADERS,
        allow_credentials=settings.CORS_ALLOW_CREDENTIALS,
        max_age=settings.CORS_MAX_AGE,
        # Let browser code read the ids `RequestIDMiddleware` sets.
        expose_headers=[REQUEST_ID_HEADER, TRACE_ID_HEADER],
    )
    fastapi_app.add_middleware(RequestIDMiddleware)
    fastapi_app.add_middleware(RequestContextMiddleware)  # keep at the bottom
