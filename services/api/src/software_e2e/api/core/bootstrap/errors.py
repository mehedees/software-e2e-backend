from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from software_e2e.api.core.errors.api_exception import APIException
from software_e2e.api.core.errors.exception_handlers import (
    api_exception_handler,
    common_http_exception_handler,
    request_validation_error_handler,
    unhandled_exception_handler,
)


def register_exception_handlers(fastapi_app: FastAPI) -> None:
    # only applicable for this particular app, no global wrapping
    fastapi_app.add_exception_handler(
        RequestValidationError, request_validation_error_handler
    )
    fastapi_app.add_exception_handler(APIException, api_exception_handler)
    fastapi_app.add_exception_handler(
        StarletteHTTPException, common_http_exception_handler
    )
    fastapi_app.add_exception_handler(Exception, unhandled_exception_handler)
