# software-e2e-backend

Another FastAPI boilerplate.

## Stack

- Python 3.15.2 (see `.python-version`)
- [FastAPI](https://fastapi.tiangolo.com/) (pinned `<0.166.0`, see [API conventions](#api-conventions)), Pydantic v2 / pydantic-settings
- SQLAlchemy 2.x
- Uvicorn
- [uv](https://docs.astral.sh/uv/) for dependency management
- [Ruff](https://docs.astral.sh/ruff/) and [pre-commit](https://pre-commit.com/) for linting and formatting

## Getting started

```sh
uv sync                        # install every workspace member (editable) and the dev tools
uv run pre-commit install      # enable the pre-commit and commit-msg hooks
cp .env.example .env           # local settings, see [Settings](#settings)
```

## Development

```sh
uv run ruff check .            # lint (add --fix to autofix)
uv run ruff format .           # format
uv run pre-commit run --all-files
```

Ruff is configured in `ruff.toml`. No test runner is set up yet.

## Running

```sh
uv run uvicorn software_e2e.api.server:app --reload   # API
uv run python -m software_e2e.worker                  # worker (placeholder entry point)
```

The API fails at startup unless the required common settings are set: `DEPLOYMENT_ENV`, the MySQL host, user, password and database, and `REDIS_HOST`.

With Docker: one `Dockerfile` with a target per service. Each image holds only its service and the libs it depends on, runs as non-root and has no dev dependencies. `.env` is not copied into the image.

```sh
docker build --target api    -t software-e2e-api .
docker build --target worker -t software-e2e-worker .
docker run --rm -p 8000:8000 --env-file .env software-e2e-api
```

When you add a workspace member, add its `pyproject.toml` to the `COPY` list in the `builder` stage.

CORS is off until `API_CORS_ALLOW_ORIGINS` is set (comma-separated; renamed from `CORS_ALLOW_ORIGINS`, which is now ignored). The other `API_CORS_*` variables are listed in `core/settings.py`.

## Layout

A [uv workspace](https://docs.astral.sh/uv/concepts/projects/workspaces/), with one package per member and `uv.lock` at the root. The root `pyproject.toml` is not installed itself; it holds the workspace, the dev group and the tool config. Every member ships one subpackage of the `software_e2e` namespace package (there is no `software_e2e/__init__.py`), e.g. `from software_e2e.libs.core.settings import get_common_settings`. The reasons are in [ADR 0003](docs/adr/0003-uv-workspace-and-images.md).

A member's dependencies go in its own `pyproject.toml`; workspace deps also need `[tool.uv.sources] <name> = { workspace = true }`. The tree leaves out each member's `src/software_e2e/<module>/` level (`libs/core/` is really `libs/src/software_e2e/libs/core/`): `services/api/server.py` is really `services/api/src/software_e2e/api/server.py`.

```
docs/adr/                     architecture decision records
services/
├── api/                      software-e2e-api -> software_e2e.api (FastAPI service)
│   ├── server.py             app entry point; the only module wiring core and routers
│   ├── settings.py           APISettings (API_*)
│   ├── routers/              routers per sub-app and version (common, v1/portal, v1/mobile)
│   └── core/                 never imports routers or server
│       ├── bootstrap/        lifespan, exception handler and middleware registrars
│       ├── errors/           APIException and the exception handlers
│       ├── middlewares/      request context, request/trace ids, access log (ASGI middlewares)
│       ├── schema/           APIResponse / APIErrorResponse envelopes
│       └── router.py         project APIRouter
└── worker/                   software-e2e-worker -> software_e2e.worker (background worker)
    ├── __main__.py           entry point
    └── settings.py           WorkerSettings (WORKER_*)
libs/                         software-e2e-libs -> software_e2e.libs (shared by all services)
├── core/                     no infra deps
│   ├── logging/              HTTP, worker and application loggers; trace id context; redaction
│   └── settings/
│       ├── base.py           BaseAppSettings: shared settings config and helpers
│       └── common.py         CommonSettings: config shared by all services
├── domain/                   domain logic, one package per module (entities, enums,
│                             services, repository Protocols); never imports infra
└── infra/                    implementations: imports core and domain
    ├── resources.py          Resources bundle; open_resources() lifecycle for API lifespan and worker
    ├── cache/                async Redis client (redis.asyncio)
    └── db/
        ├── engine.py         async engine and session maker (aiomysql)
        ├── alembic.ini       `uv run alembic -c libs/src/software_e2e/libs/infra/db/alembic.ini ...`
        ├── migrations/       Alembic env (async) and versions
        ├── models/           SQLAlchemy models, one module per domain module
        └── repositories/     implementations of domain/<module>/repositories.py
```

## Settings

Settings come from environment variables, with `.env` as a fallback. `.env.example` lists every key. The reasons behind the rules are in [ADR 0002](docs/adr/0002-settings-management.md).

| Kind | Class | Env var |
|---|---|---|
| Shared by all services (MySQL, Redis, ...) | `CommonSettings` in `software_e2e/libs/core/settings/common.py` | `<RESPONSIBILITY>_<KEY>`, e.g. `MYSQL_HOST` |
| Used by one service | that service's `settings.py` | `<SERVICE>_<RESPONSIBILITY>_<KEY>`, e.g. `API_CORS_ALLOW_ORIGINS` |

- MySQL pool and Redis tuning keys (`MYSQL_POOL_*`, `REDIS_DB`, ...) are listed in `.env.example`.
- Every settings class subclasses `BaseAppSettings`, which has no fields. A subclass sets only `env_prefix`.
- A service class never subclasses `CommonSettings`. Code reads `get_common_settings()` for shared values and the service's `get_settings()` for its own. Don't instantiate the classes directly.
- Field names are upper case, and env names are case-sensitive. A field name is the env var minus the service prefix (`CORS_ALLOW_ORIGINS` on `APISettings`).
- Common names never start with a service prefix. A new service picks a prefix no other service uses.
- Names describing the app or service itself have no responsibility part: `DEPLOYMENT_ENV` (`dev`, `sit`, `uat` or `prod`), `DEBUG` and `LOG_LEVEL` in `CommonSettings`, and `API_TITLE`, `API_VERSION`, `API_DOCS_URL` and the like in `APISettings`. Project name, description and version default to the libs package's `libs/pyproject.toml`.
- Logs go to stdout as text in dev and JSON elsewhere; `LOG_FORMAT` (`text` or `json`) overrides it. The logger types are described in `core/logging/loggers.py`. Values of sensitive keys (tokens, passwords, ...) are masked in every record; see `core/logging/redaction.py`.
- In prod (`DEPLOYMENT_ENV=prod`), the API's OpenAPI schema and doc pages are always off, and `DEBUG=true` prints a warning at startup.

## API conventions

Details and examples live in the code. This section lists the rules and where to look. The reasons behind them are in [ADR 0001](docs/adr/0001-api-responses-routing-and-errors.md).

- **Response bodies:** return `APIResponse[T]` on success and raise `APIException` for errors. Every error goes out as `APIErrorResponse`. See `core/schema/response.py`.
- **Routes:** register them on `software_e2e.api.core.router.APIRouter`, not `fastapi.APIRouter` or `@app.get(...)`. It also serves the trailing-slash form of each path and documents the 422 response. See `core/router.py`.
- **Error statuses in OpenAPI:** declare them per route, e.g. `responses={409: {"model": APIErrorResponse}}`. Don't declare 422 app-wide.
- **Schema models:** use `#` comments, not docstrings. Pydantic publishes a model's docstring in `/docs`.
- **FastAPI upgrades:** the router relies on FastAPI's private `get_flat_params`. Before you raise the pin, follow the checklist at that import in `core/router.py`.

## Commit messages

Commits must follow [Conventional Commits](https://www.conventionalcommits.org/). A `commit-msg` pre-commit hook enforces this:

```
type(optional-scope): short description
```

Allowed types: `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore`, `revert`.

Examples: `feat(auth): add token refresh`, `fix: handle empty payload`.

## License

See [LICENSE](LICENSE).
