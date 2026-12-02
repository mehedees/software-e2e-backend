from asyncio import CancelledError
from collections.abc import Iterator
from contextlib import contextmanager
from time import perf_counter
from typing import Any

from software_e2e.libs.core.logging.context import bind_trace_id, generate_trace_id
from software_e2e.libs.core.logging.filters import mark_exception_logged
from software_e2e.libs.core.logging.loggers import get_worker_logger


@contextmanager
def task_lifecycle(
    task_name: str,
    *,
    task_id: str | None = None,
    parent_trace_id: str | None = None,
    **metadata: Any,
) -> Iterator[str]:
    """Log a task run's start and end, and bind a new trace id for it.

    Every run gets its own trace id, even a retry or a duplicate delivery of the
    same `task_id`, so each run's records can be told apart. `parent_trace_id`
    is the trace id of whatever enqueued the task (an API request or another
    task) and links the run to it. Pass the yielded trace id on as the
    `parent_trace_id` of any task this one enqueues.

    `task started` carries the task's metadata; the record that ends the run
    carries only its outcome (`status`, `duration_ms`), linked to the start by
    the shared trace id.

    A failure is logged as `task failed` at error level with the traceback.
    Cancellation, Ctrl-C and `SystemExit` are not failures: they are logged as
    `task cancelled` at warning level, without a traceback. Either way the
    exception is re-raised.

    Works in sync and async code:

        with task_lifecycle("send_email", task_id=msg.id,
                            parent_trace_id=msg.headers.get("trace_id")):
            ...
    """
    logger = get_worker_logger()
    trace_id = generate_trace_id()
    fields = {
        "task_name": task_name,
        "task_id": task_id,
        "parent_trace_id": parent_trace_id,
        **metadata,
    }
    started = perf_counter()

    def outcome(status: str, **more: Any) -> dict[str, Any]:
        return {"status": status, **more, "duration_ms": _ms(started)}

    with bind_trace_id(trace_id):
        logger.info("task started", extra=fields)
        try:
            yield trace_id
        except (CancelledError, KeyboardInterrupt, SystemExit) as exc:
            logger.warning(
                "task cancelled",
                extra=outcome("cancelled", reason=type(exc).__name__),
            )
            raise
        except Exception as exc:
            logger.exception("task failed", extra=outcome("failure"))
            mark_exception_logged(exc)
            raise
        logger.info("task completed", extra=outcome("success"))


def _ms(started: float) -> float:
    return round((perf_counter() - started) * 1000, 2)
