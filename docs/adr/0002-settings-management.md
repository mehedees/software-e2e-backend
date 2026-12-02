# 2. Settings management across services

- **Status:** Accepted
- **Date:** 2026-11-21

This ADR records what was decided and why. The settings classes themselves
live in `src/app/libs/settings/` and in each service's `settings.py`;
their docstrings cover usage.

## Context

The API, the worker and future services share the same backing services
(MySQL, Redis, ...). Each service also has settings only it uses, such as
CORS for the API. The two kinds need to stay apart, and env var names must
never clash.

Deployment shapes the answer:

- In production each service gets its own env block or ConfigMap.
- In development a single shared `.env` is the simple option. A `.env` per
  service also works.

The same key has to mean the same thing in both setups.

## Decision

### 1. A field-less base, one common config, one flat class per service

```
BaseAppSettings(BaseSettings)     libs/settings/base.py: config + helpers, no fields
├── CommonSettings                libs/settings/common.py: no prefix
├── APISettings                   api_service/core/settings.py: env_prefix="API_"
└── WorkerSettings                worker/settings.py: env_prefix="WORKER_"
```

- `BaseAppSettings` owns the configuration every settings class shares (see
  §3) and shared helpers such as `CommaSeparatedList`. It never has fields,
  and subclasses set only `env_prefix` in their own `model_config`. Pydantic
  merges `model_config` down the class tree.
- `CommonSettings` in `src/app/libs/settings/common.py` holds every shared setting
  as flat fields, with no `env_prefix`. It is read through
  `get_common_settings()`.
- Each service has one flat settings class with a service `env_prefix`:
  `APISettings` (`API_`) in `api_service/core/settings.py`, and
  `WorkerSettings` (`WORKER_`) in `worker/settings.py`. Each is read through
  that service's `get_settings()`.
- Both accessors are cached, so the environment is read once per process.
- A service class subclasses `BaseAppSettings`. It never inherits from or
  includes `CommonSettings`. Code
  that needs shared settings calls `get_common_settings()`.

### 2. Naming

| Kind | Env var | Field |
|---|---|---|
| Common | `<RESPONSIBILITY>_<KEY>`, e.g. `MYSQL_HOST` | `MYSQL_HOST` on `CommonSettings` |
| Service-specific | `<SERVICE>_<RESPONSIBILITY>_<KEY>`, e.g. `API_CORS_ALLOW_ORIGINS` | `CORS_ALLOW_ORIGINS` on `APISettings` |

- Field names are upper case and match the env var with the service prefix
  removed.
- Common settings never start with a service prefix (`API_`, `WORKER_`, ...).
- Each new service picks a prefix no other service uses.
- Exception: a field whose responsibility is the app or service itself has
  no responsibility part. That covers the common app-wide flags (`DEBUG`,
  `LOG_LEVEL`, `DEPLOYMENT_ENV`) and a service's own metadata (`API_TITLE`,
  `API_VERSION`, `API_DOCS_URL`, ...). These conventional names read better
  than `APP_DEBUG` or `API_SERVICE_TITLE`.

### 3. `.env` handling and case sensitivity

`BaseAppSettings` sets `env_file=".env"`, `env_file_encoding="utf-8"`,
`extra="ignore"`, `case_sensitive=True` and `hide_input_in_errors=True` for
every subclass. The last keeps validation errors from echoing every input,
secrets included, into startup logs.

- `extra="ignore"` lets one shared dev `.env` hold every service's keys.
- `case_sensitive=True` makes the upper-case naming binding: a lowercase
  `mysql_host` is ignored rather than quietly matched. A required field then
  fails loudly, and an optional one falls back to its default. Real env vars override `.env`.
`.env.example` lists every key and is committed. `.env` is gitignored.

## Why

- **Prefixes prevent clashes.** Service-specific names are always under that
  service's prefix, and common names never use one. Two services can't claim
  the same key, and a service can't shadow a common one. That holds in a
  shared `.env` and in separate ConfigMaps alike.
- **Classes stay separate because pydantic's `env_prefix` applies to
  inherited fields too.** If `APISettings` inherited `CommonSettings`,
  `MYSQL_HOST` would become `API_MYSQL_HOST`.
- **Shared code depends only on shared settings.** Shared code in `libs`,
  such as a DB engine or Redis client, reads `CommonSettings` without
  importing any service.
- **One place for shared configuration.** The `.env` file, the
  case-sensitivity rule and the helpers are defined once in the base, so
  services can't drift apart.

## Alternatives considered

- **A class per concern** (`DatabaseSettings` with `DB_`, and so on) composed
  into each service. Rejected: we want one common config, not many small
  ones.
- **Inheriting the common config** (`APISettings(CommonSettings)`).
  Rejected for the `env_prefix` reason above, and because a subclass can
  silently shadow a shared field. Inheriting a base with no fields
  (`BaseAppSettings`) has neither problem, and that is what we use.
- **Repeating the config in each class.** Rejected: the four config values
  would drift apart across services.
- **One nested model with `__`** (`API__CORS__ALLOW_ORIGINS`). Rejected:
  every env block inherits the noisy names.
- **Unprefixed service settings** (`CORS_ALLOW_ORIGINS`). Rejected: two
  services needing the same kind of setting would collide in a shared `.env`.

## Consequences

- The API's CORS env vars move from `CORS_*` to `API_CORS_*`.
- Shared MySQL and Redis hosts are required, so a service fails at startup
  without them.
- Nothing checks the naming rules automatically yet. A test that collects
  every class's env names and asserts they're unique can enforce them later.
