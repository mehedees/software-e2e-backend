import functools
import json
import logging
from datetime import UTC, datetime
from pathlib import PurePath
from typing import Any

from software_e2e.libs.core import NAMESPACE
from software_e2e.libs.core.logging.filters import extra_fields

# Fields every formatted record has. An `extra=` field with one of these names
# is written as `extra_<name>` instead, so it can't overwrite the real one.
_FIXED_FIELDS = frozenset(
    {"ts", "level", "logger", "source", "trace_id", "message", "exception", "stack"}
)


def _extras(record: logging.LogRecord) -> dict[str, Any]:
    return {
        f"extra_{k}" if k in _FIXED_FIELDS else k: v
        for k, v in extra_fields(record).items()
    }


@functools.cache
def _module_path(pathname: str, fallback: str) -> str:
    """`.../src/<NAMESPACE>/libs/domain/orders/services.py` -> `libs.domain.orders.services`.

    Files outside the `NAMESPACE` package (uvicorn, SQLAlchemy) keep the
    record's `module`, the bare file name.
    """
    parts = PurePath(pathname).with_suffix("").parts
    if NAMESPACE not in parts:
        return fallback
    index = len(parts) - 1 - parts[::-1].index(NAMESPACE)
    return ".".join(parts[index + 1 :]) or fallback


def _source(record: logging.LogRecord) -> str:
    """Where the record was written: `module.path:function:line`."""
    module = _module_path(record.pathname, record.module)
    return f"{module}:{record.funcName}:{record.lineno}"


def _quote(value: Any) -> str:
    """Quote a text-format value, escaping quotes, backslashes and newlines."""
    return json.dumps("-" if value is None else str(value), ensure_ascii=False)


def _timestamp(record: logging.LogRecord) -> str:
    """UTC with millisecond precision and a `Z` suffix: `2026-11-29T08:28:39.063Z`."""
    return (
        datetime.fromtimestamp(record.created, UTC)
        .isoformat(timespec="milliseconds")
        .replace("+00:00", "Z")
    )


class JsonFormatter(logging.Formatter):
    """One JSON object per line: `ts`, `level`, `logger`, `source`, `trace_id`, any
    `extra=` fields, then `message`. Only a traceback (`exception`, `stack`)
    comes after the message."""

    def format(self, record: logging.LogRecord) -> str:
        data: dict[str, Any] = {
            "ts": _timestamp(record),
            "level": record.levelname,
            "logger": record.name,
            "source": _source(record),
            "trace_id": getattr(record, "trace_id", None),
            **_extras(record),
            "message": record.getMessage(),
        }
        if record.exc_info:
            data["exception"] = self.formatException(record.exc_info)
        if record.stack_info:
            data["stack"] = self.formatStack(record.stack_info)
        return json.dumps(data, default=str, ensure_ascii=False)


class TextFormatter(logging.Formatter):
    """`ts LEVEL logger source [trace_id] key="value" ... message` for local
    development. Every value is quoted. A traceback follows on the next lines."""

    def format(self, record: logging.LogRecord) -> str:
        trace_id = getattr(record, "trace_id", None) or "-"
        parts = [
            _timestamp(record),
            f"{record.levelname:<8}",
            record.name,
            _source(record),
            f"[{trace_id}]",
        ]
        parts.extend(f"{k}={_quote(v)}" for k, v in _extras(record).items())
        parts.append(record.getMessage())
        line = " ".join(parts)
        if record.exc_info:
            line += "\n" + self.formatException(record.exc_info)
        if record.stack_info:
            line += "\n" + self.formatStack(record.stack_info)
        return line
