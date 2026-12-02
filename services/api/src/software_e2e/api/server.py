"""API entry point and composition root.

The only module that wires `core` and `routers` together. Dependencies point
one way: `server` -> `routers` -> `core` -> `settings`. `core` never imports
`routers` or `server`.
"""

from fastapi import FastAPI

from software_e2e.api.core.bootstrap.errors import register_exception_handlers
from software_e2e.api.core.bootstrap.lifespan import lifespan
from software_e2e.api.core.bootstrap.middlewares import register_middlewares
from software_e2e.api.core.schema.response import FirewallError, InternalServerError
from software_e2e.api.routers.common.router import common_router
from software_e2e.api.routers.v1.mobile.router import v1_mobile_router
from software_e2e.api.routers.v1.portal.router import v1_portal_router
from software_e2e.api.settings import APISettings, get_settings
from software_e2e.libs.core.logging import configure_logging
from software_e2e.libs.core.settings import CommonSettings, get_common_settings

COMMON_RESPONSES = {
    403: {"model": FirewallError, "description": "Blocked by firewall"},
    500: {"model": InternalServerError, "description": "Internal Server Error"},
}


def create_app(api_settings: APISettings, common_settings: CommonSettings) -> FastAPI:
    root_app = FastAPI(
        debug=common_settings.DEBUG,
        lifespan=lifespan,
        title=api_settings.TITLE,
        summary=api_settings.SUMMARY,
        description=api_settings.DESCRIPTION,
        version=common_settings.PROJECT_VERSION,
        openapi_url=api_settings.OPENAPI_URL,
        responses=COMMON_RESPONSES,
    )

    # setup root app
    register_middlewares(root_app, api_settings)
    register_exception_handlers(root_app)

    # create sub apps
    portal_app = FastAPI(
        debug=common_settings.DEBUG,
        openapi_url=api_settings.OPENAPI_URL,
        responses=COMMON_RESPONSES,
    )
    mobile_app = FastAPI(
        debug=common_settings.DEBUG,
        openapi_url=api_settings.OPENAPI_URL,
        responses=COMMON_RESPONSES,
    )

    # mount apps
    root_app.mount(api_settings.PORTAL_API_URL_PREFIX, portal_app)
    root_app.mount(api_settings.MOBILE_API_URL_PREFIX, mobile_app)

    # register common exception handlers for each sub-app
    register_exception_handlers(portal_app)
    register_exception_handlers(mobile_app)

    # include routers
    root_app.include_router(common_router, prefix="", tags=["common"])
    portal_app.include_router(v1_portal_router, prefix="/v1", tags=["v1"])
    mobile_app.include_router(v1_mobile_router, prefix="/v1", tags=["v1"])

    return root_app


configure_logging(get_common_settings())

app: FastAPI = create_app(
    api_settings=get_settings(), common_settings=get_common_settings()
)
