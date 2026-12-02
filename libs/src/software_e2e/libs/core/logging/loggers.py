"""The three logger types and how to get them.

- HTTP (`get_http_logger`): one record when a request starts, with the
  request's metadata, and one when it ends, with only its outcome. Written
  only by the API's access log middleware.
- Worker (`get_worker_logger`): one record when a task starts, with the
  task's metadata and its caller's trace id, and one when it ends, with only
  its outcome. Written only by `task_lifecycle`.
- Application (`get_app_logger`): everything else, i.e. business logic. It is
  one shared logger, so no module name is passed. Each
  record's `source` field (module, function, line) says where it was written.
  Don't pass request or task metadata through `extra=`; each record carries
  the current `trace_id`, which links it to the request or task above it.
"""

import logging

from software_e2e.libs.core import NAMESPACE

HTTP_LOGGER = f"{NAMESPACE}.http"
WORKER_LOGGER = f"{NAMESPACE}.worker"
APP_LOGGER = f"{NAMESPACE}.app"


def get_http_logger() -> logging.Logger:
    return logging.getLogger(HTTP_LOGGER)


def get_worker_logger() -> logging.Logger:
    return logging.getLogger(WORKER_LOGGER)


def get_app_logger() -> logging.Logger:
    """Return the application logger, shared by all business logic."""
    return logging.getLogger(APP_LOGGER)
