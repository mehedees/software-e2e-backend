import logging
from typing import Any

from software_e2e.libs.core import NAMESPACE
from software_e2e.libs.core.logging.context import get_trace_id
from software_e2e.libs.core.logging.redaction import (
    REDACTED,
    is_sensitive,
    redact_text,
    redact_value,
)

# Attributes every `LogRecord` has. Anything else on a record came from
# `extra=` and is written out as a field.
_RECORD_ATTRS = frozenset(
    vars(logging.LogRecord("", 0, "", 0, "", None, None)).keys()
    | {"message", "asctime", "trace_id", "taskName", "color_message"}
)


def extra_fields(record: logging.LogRecord) -> dict[str, Any]:
    """Return the fields a record got from `extra=`."""
    return {k: v for k, v in vars(record).items() if k not in _RECORD_ATTRS}


class TraceIdFilter(logging.Filter):
    """Add the current trace id to every record as `record.trace_id`.

    Attached to the handler, not to a logger, so third-party records (uvicorn,
    SQLAlchemy) get it too.
    """

    def filter(self, record: logging.LogRecord) -> bool:
        record.trace_id = get_trace_id()
        return True


class RedactionFilter(logging.Filter):
    """Mask sensitive values in a record's `extra=` fields and message.

    Attached to the handler, so it covers every logger. What counts as
    sensitive is described in `redaction.py`.
    """

    def filter(self, record: logging.LogRecord) -> bool:
        for key, value in extra_fields(record).items():
            setattr(record, key, REDACTED if is_sensitive(key) else redact_value(value))
        try:
            message = record.getMessage()
        except Exception:  # bad format args: leave it to the handler to report
            return True
        redacted = redact_text(message)
        if redacted != message:
            record.msg, record.args = redacted, None
        return True


_LOGGED_MARK = f"_{NAMESPACE}_logged"


def mark_exception_logged(exc: BaseException) -> None:
    """Record that `exc`'s traceback has been logged, with its trace id.

    Call it right after logging an exception you re-raise. Uvicorn's own
    "Exception in ASGI application" record for it, written after the trace id
    is reset, is then dropped (`DropLoggedExceptionFilter`).
    """
    setattr(exc, _LOGGED_MARK, True)


class DropLoggedExceptionFilter(logging.Filter):
    """Drop a record whose exception was already logged (see `mark_exception_logged`).

    Attached only to the `uvicorn.error` logger, so it removes uvicorn's
    duplicate traceback and never a record our own code writes about the
    same exception.
    """

    def filter(self, record: logging.LogRecord) -> bool:
        exc = record.exc_info[1] if record.exc_info else None
        return not getattr(exc, _LOGGED_MARK, False)
