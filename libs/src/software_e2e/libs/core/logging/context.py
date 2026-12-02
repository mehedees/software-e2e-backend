from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from uuid import uuid7

_trace_id: ContextVar[str | None] = ContextVar("trace_id", default=None)


def generate_trace_id() -> str:
    """Return a new unique trace id (UUIDv7, so ids sort by creation time)."""
    return uuid7().hex


def get_trace_id() -> str | None:
    """Return the trace id of the request or task this code runs under, if any."""
    return _trace_id.get()


@contextmanager
def bind_trace_id(trace_id: str | None) -> Iterator[None]:
    """Set the current trace id for the duration of the `with` block.

    Every log record written inside the block carries it (see `TraceIdFilter`).
    The HTTP middleware binds the request's id and `task_lifecycle` binds the
    task's. The previous value is restored on exit, so blocks can nest.
    """
    token = _trace_id.set(trace_id)
    try:
        yield
    finally:
        _trace_id.reset(token)
