# 1. API responses, routing and error handling

- **Status:** Accepted
- **Date:** 2026-11-21

This ADR records what was decided and why. How each piece works, with
examples, lives in the code it points to. Update those docstrings rather than
copying details here.

## Context

Every endpoint in `api_service` needs the same answers to four questions:

1. What does a response body look like, on success and on error?
2. How are routes registered, and how do they show up in OpenAPI?
3. How does endpoint code signal an error?
4. How does each kind of failure (validation, routing, deliberate errors,
   bugs) become a response?

FastAPI's defaults answer each one differently. Successes are bare payloads.
Errors are `{"detail": ...}`, where `detail` is a string for `HTTPException`
and a list of Pydantic errors for 422. Unhandled exceptions are plain-text
500s. `/users` and `/users/` are linked by a 307 redirect. And every route
that takes input documents a 422 with `HTTPValidationError`. Clients would
have to decode several error shapes, and the OpenAPI schema wouldn't match
what the API actually returns.

## Decision

### 1. Response schema: two envelopes that share no fields

Defined in `core/schema/response.py`.

- **Success (2xx):** `APIResponse[T]`, i.e. `{"data": T}`. `data` is never
  null. Endpoints with nothing to return use `APIResponse[DataEmpty]`
  (`{"data": {}}`), not 204.
- **Error (4xx/5xx):** `APIErrorResponse`, i.e.
  `{"code": str, "message": str, "errors": [ErrorDetail]}`. All keys are
  always present, and `errors` is always a list.
  `ErrorDetail` is `{field, message, code}`. `field` is a dotted location
  such as `body.email`.
- The HTTP status tells the client which envelope it got. Clients branch on
  `code`. `message` is a fallback for humans, and clients localize their own
  copy.
- Schema models use `#` comments, not docstrings, because Pydantic publishes
  docstrings in `/docs`.

**Why:** Clients get exactly two shapes to decode, chosen by status. Because
the envelopes share no fields, there's no `code`/`message` on successes
(the status already says OK) and no nullable `data` on errors. An empty 204
body would break clients that decode every 2xx as `{"data": ...}`.

### 2. Routing: the project `APIRouter`

Defined in `core/router.py`. Register every route on
`api_service.core.router.APIRouter`, never on `fastapi.APIRouter`
or with `@app.get(...)`. It does two things:

- **Trailing slash:** each route is also registered at its trailing-slash
  twin, hidden from OpenAPI, so `/users` and `/users/` both resolve without
  a redirect.
- **422 in OpenAPI:** a route that takes input (path/query/header/cookie
  params or a body, including from the router's and route's dependencies)
  documents a 422 with `APIErrorResponse`. This uses the same rule as
  FastAPI's own default 422, which would otherwise document the wrong
  schema (`HTTPValidationError`). A 422, `4XX` or `default` declared on the
  route or router is left alone.

Other error statuses are declared per route, e.g.
`responses={409: {"model": APIErrorResponse}}`. 422 is not declared
app-wide, because FastAPI merges app-level responses into every route,
including routes that take no input.

**Why:** OpenAPI should describe the bodies the handlers actually send, and
a slash shouldn't cost clients a redirect round trip.

**Cost:** the 422 rule depends on FastAPI's private `get_flat_params`. So
FastAPI is pinned to `<0.166.0`, and raising the pin requires the checklist
at that import in `core/router.py`. Dependencies added through
`include_router(..., dependencies=...)` or `FastAPI(dependencies=...)` are
not visible to the router. If only those take input, the wrong default
schema shows.

### 3. Raising errors: `APIException`

Defined in `core/errors/api_exception.py`. Endpoints signal errors by
raising `APIException(status_code=..., code=..., message=..., errors=[...])`,
not by returning error bodies or raising `HTTPException`. If `message` is
omitted, the standard reason phrase for the status is used.

**Why:** a single exception type maps one-to-one onto `APIErrorResponse`,
including field-level `errors`. `HTTPException.detail` doesn't have that
structure.

### 4. Exception handling: one handler per exception kind

Defined in `core/bootstrap/exception_handlers.py` and installed with
`register_exception_handlers(app)`. Every error leaves the API as an
`APIErrorResponse`:

| Exception | Status | `code` | Notes |
|---|---|---|---|
| `RequestValidationError` | 422 | `VALIDATION_ERROR` | Pydantic errors become `ErrorDetail`s. `input` is dropped so submitted values, such as passwords, are never echoed back. |
| `APIException` | as raised | as raised | `message` falls back to the reason phrase. |
| Starlette `HTTPException` (covers FastAPI's subclass and routing 404/405) | as raised | status name, e.g. `NOT_FOUND` | A string `detail` becomes `message`. Headers such as `Allow` and `WWW-Authenticate` are kept. |
| `Exception` (anything else) | 500 | `INTERNAL_ERROR` | No details go to the client. Starlette re-raises the exception afterwards so it gets logged. |

The handlers stay separate rather than merged into one:

- Starlette runs an `Exception` handler in the outermost
  `ServerErrorMiddleware`. That layer re-raises, logs the exception as a
  server error, and responds outside user middleware. A single catch-all
  would therefore never see `HTTPException` or `RequestValidationError`,
  because FastAPI's default handlers in `ExceptionMiddleware` catch those
  first and return `{"detail": ...}`. It would also treat every
  `APIException` as a crash.
- Registering a single function for the other three classes would only redo
  Starlette's lookup by exception class with an `isinstance` chain, and
  would lose the precise `exc` type. The shared parts (`_error_response`,
  `_status_name`, `_status_phrase`) are already factored out.

## Consequences

- Clients handle exactly two body shapes. Every error, including the
  framework's own, has the same `{code, message, errors}` form.
- Endpoint code has two rules: return `APIResponse[T]`, and raise
  `APIException` for errors you expect. Everything else falls through to
  the 500 handler.
- The generated OpenAPI matches the real 422 body, provided routes go
  through the project `APIRouter`.
- FastAPI upgrades need a manual check (see `core/router.py`) until there
  is a test for it. That test is the first one planned (see `CLAUDE.md`).
- 500 responses come from `ServerErrorMiddleware`, outside user middleware,
  so they won't carry headers that middleware adds. For CORS, a browser
  will report a CORS error instead of the JSON 500. Revisit this when CORS
  or similar middleware is added.
