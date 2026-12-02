# 3. uv workspace, namespace package and per-service images

- **Status:** Accepted
- **Date:** 2026-11-26

This ADR records what was decided and why. The layout is in the README, the
image build in `Dockerfile`, and each member's dependencies in its own
`pyproject.toml`.

## Context

The API and the worker each ship as their own Docker image. Until now one
distribution, `software-e2e-backend`, shipped three top-level modules:
`api_service`, `worker` and `libs`. That had two problems:

- Every image held every service's code and dependencies. The worker would
  carry FastAPI, and the API would carry whatever the worker needs later.
- The generic import names could clash with other installed packages.
  `worker` is already a package on PyPI, and `libs` is just as likely to clash.

## Decision

### 1. A uv workspace with one package per member

```
pyproject.toml   workspace root, not installed (`[tool.uv] package = false`)
services/api     software-e2e-api
services/worker  software-e2e-worker
libs/common      software-e2e-common
```

- Each member lists its own dependencies. Services depend on libs through
  `[tool.uv.sources] ... = { workspace = true }`.
- One `uv.lock` at the root pins the whole workspace, so every service resolves
  the same versions.
- The root depends on every member, so a plain `uv sync` installs them all
  (editable) for local work. The dev group and the tool config (ruff,
  pre-commit) stay at the root.

### 2. A `software_e2e` namespace package

Each member ships one subpackage of `software_e2e` (`software_e2e.api`,
`software_e2e.worker`, `software_e2e.common`) through a dotted
`[tool.uv.build-backend] module-name`. No member has a
`software_e2e/__init__.py`. That makes it a PEP 420 namespace package, so the
members combine under one name when installed together. Only one top-level
name has to stay unique.

### 3. One Dockerfile, one target per service

A shared `builder` stage copies `uv.lock` and every member's `pyproject.toml`,
because `--locked` checks the whole workspace. Each `<service>-builder` stage
then runs `uv sync --package <dist>`, dependencies first and source second, and
copies in only the `src/` folders that service needs. Each final target
(`api`, `worker`) gets only its own venv. `api` is the last stage, so a plain
`docker build` produces the API image.

### 4. Project info reads the common lib's metadata

`CommonSettings.PROJECT_NAME/DESCRIPTION/VERSION` keep their place from
ADR 0002, but their defaults now come from the `software-e2e-common` package.
It is installed in every image, while the root package is installed nowhere.

### 5. Paths in earlier ADRs

ADR 0001 and ADR 0002 name the old paths and modules (`api_service`, `libs`,
`src/app/...`). Read them as `software_e2e.api` and `software_e2e.common` in
the layout above. Those ADRs are accepted and are not rewritten.

## Alternatives considered

- **One distribution, one Dockerfile with targets.** This is the smallest
  change, but every image still holds all the code and dependencies, and the
  generic names stay.
- **Prefixed top-level names** (`e2e_api`, `e2e_worker`, `e2e_common`). The
  tooling is plainer, but there are three top-level names to keep unique
  instead of one.
- **A Dockerfile per service.** The base image, the uv version and the lock
  handling would be repeated in each file and could drift apart.
- **Project info from each service's own package.** Each service would report
  its own version, but `PROJECT_*` would have to move out of `CommonSettings`,
  which ADR 0002 put there. That can be revisited when the services' versions
  diverge.

## Consequences

- A new member needs its own `pyproject.toml` and a line in the `builder`
  stage's `COPY` list. A new service also needs its own builder stage and
  target.
- The version the API reports is the common lib's version until decision 4
  changes.
