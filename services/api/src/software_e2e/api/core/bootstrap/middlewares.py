from fastapi import FastAPI
from starlette.middleware.cors import CORSMiddleware

from software_e2e.api.core.middlewares.access_log import AccessLogMiddleware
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
    # Order from the outside in: RequestContext -> RequestID -> AccessLog -> CORS.
    fastapi_app.add_middleware(  # inside AccessLog and RequestID, so preflights get ids and are logged
        CORSMiddleware,
        allow_origins=settings.CORS_ALLOW_ORIGINS,
        allow_methods=settings.CORS_ALLOW_METHODS,
        allow_headers=settings.CORS_ALLOW_HEADERS,
        allow_credentials=settings.CORS_ALLOW_CREDENTIALS,
        max_age=settings.CORS_MAX_AGE,
        # Let browser code read the ids `RequestIDMiddleware` sets.
        expose_headers=[REQUEST_ID_HEADER, TRACE_ID_HEADER],
    )
    fastapi_app.add_middleware(AccessLogMiddleware)  # needs the ids RequestID sets
    fastapi_app.add_middleware(RequestIDMiddleware)
    fastapi_app.add_middleware(RequestContextMiddleware)  # keep at the bottom
