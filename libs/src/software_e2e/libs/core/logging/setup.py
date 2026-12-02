import logging.config

from software_e2e.libs.core.logging.filters import (
    DropLoggedExceptionFilter,
    RedactionFilter,
    TraceIdFilter,
)
from software_e2e.libs.core.logging.formatting import JsonFormatter, TextFormatter
from software_e2e.libs.core.logging.loggers import get_app_logger
from software_e2e.libs.core.settings import (
    CommonSettings,
    DeploymentEnv,
    LogFormat,
)

_FORMATTERS = {LogFormat.JSON: JsonFormatter, LogFormat.TEXT: TextFormatter}


def configure_logging(settings: CommonSettings) -> None:
    """Send every log record to stdout in one format. Call once at startup,
    from the service's composition root.

    `LOG_FORMAT` picks the format; unset, it is text in dev and JSON elsewhere.
    Uvicorn's loggers go through the same handler, except `uvicorn.access`,
    which is off because the API's access log middleware replaces it.
    Uvicorn doesn't log an exception again once it has been logged with its
    trace id (`mark_exception_logged`). Sensitive values are masked in every
    record (`redaction.py`).
    """
    log_format = settings.LOG_FORMAT or (
        LogFormat.TEXT
        if settings.DEPLOYMENT_ENV is DeploymentEnv.DEV
        else LogFormat.JSON
    )
    logging.config.dictConfig(
        {
            "version": 1,
            "disable_existing_loggers": False,
            "filters": {
                "trace_id": {"()": TraceIdFilter},
                "redact": {"()": RedactionFilter},
                "drop_logged_exception": {"()": DropLoggedExceptionFilter},
            },
            "formatters": {"default": {"()": _FORMATTERS[log_format]}},
            "handlers": {
                "stdout": {
                    "class": "logging.StreamHandler",
                    "stream": "ext://sys.stdout",
                    "filters": ["trace_id", "redact"],
                    "formatter": "default",
                }
            },
            "root": {"level": settings.LOG_LEVEL.value, "handlers": ["stdout"]},
            "loggers": {
                "uvicorn": {"handlers": ["stdout"], "propagate": False},
                "uvicorn.error": {
                    "handlers": [],
                    "propagate": True,
                    "filters": ["drop_logged_exception"],
                },
                "uvicorn.access": {"handlers": [], "propagate": False},
            },
        }
    )

    if settings.DEBUG and settings.DEPLOYMENT_ENV is DeploymentEnv.PROD:
        get_app_logger().warning("DEBUG is enabled with DEPLOYMENT_ENV=prod")
