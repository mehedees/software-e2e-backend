from asyncio import CancelledError

from starlette.datastructures import Headers
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from software_e2e.api.core.middlewares.context import get_request_context
from software_e2e.libs.core.logging import get_http_logger, mark_exception_logged

# Longer user agents are cut to this many characters.
_MAX_USER_AGENT = 512


class AccessLogMiddleware:
    """Log each HTTP request on the HTTP logger: once when it starts, with the
    request's metadata, and once when it ends, with only the outcome (status
    and duration). The shared `trace_id` links the two, so the metadata isn't
    repeated. Business logic in between logs on the application logger.

    Bodies are never logged. The query string is, with sensitive values
    masked (`libs.core.logging.redaction`). The record that ends a request is
    one of:

    - `request completed`: a response was sent.
    - `request failed`: the app raised. The traceback is logged here, while
      the trace id is still bound, and the exception is re-raised so the 500
      envelope is still sent. It is marked as logged, so uvicorn's own
      traceback for it is dropped.
    - `request cancelled`: the request was cancelled (e.g. at shutdown) before
      it finished. `status_code` is set only if a response had started.

    Needs `RequestIDMiddleware` outside it: register it above that one in
    `core.bootstrap.middlewares`.
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app
        self.logger = get_http_logger()

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        ctx = get_request_context()
        user_agent = Headers(scope=scope).get("user-agent")
        self.logger.info(
            "request started",
            extra={
                "method": ctx.method,
                "path": ctx.path,
                "query": scope.get("query_string", b"").decode("latin-1"),
                "client_host": ctx.client_host,
                "user_agent": user_agent and user_agent[:_MAX_USER_AGENT],
                "request_id": ctx.request_id,
                "correlation_id": ctx.correlation_id,
            },
        )

        status_code: int | None = None

        async def send_with_status(message: Message) -> None:
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = message["status"]
            await send(message)

        def outcome(code: int | None) -> dict[str, int | float | None]:
            return {"status_code": code, "duration_ms": round(ctx.elapsed_ms, 2)}

        try:
            await self.app(scope, receive, send_with_status)
        except CancelledError:
            self.logger.warning("request cancelled", extra=outcome(status_code))
            raise
        except Exception as exc:
            self.logger.exception("request failed", extra=outcome(status_code or 500))
            # Uvicorn would log it again, without the trace id.
            mark_exception_logged(exc)
            raise
        self.logger.info("request completed", extra=outcome(status_code))
