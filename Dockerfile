# One Dockerfile, one target per service (ADR 0003):
#   docker build --target api    -t software-e2e-api .
#   docker build --target worker -t software-e2e-worker .
# A plain `docker build` builds the last stage (api).
# Each image installs only its service and the workspace libs it depends on.
# Runtime settings come from env vars (see .env.example); .env is not copied in.

ARG PYTHON_VERSION=3.15.2

FROM python:${PYTHON_VERSION}-slim AS builder

COPY --from=ghcr.io/astral-sh/uv:0.13 /uv /bin/uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=0 \
    UV_NO_DEV=1

WORKDIR /app

# `--locked` checks the whole workspace, so every member's pyproject.toml is
# needed here (not its source). Add new members to this list.
COPY pyproject.toml uv.lock ./
COPY libs/pyproject.toml libs/
COPY services/api/pyproject.toml services/api/
COPY services/worker/pyproject.toml services/worker/


FROM builder AS api-builder
# Dependencies first, so code changes don't invalidate this layer.
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-editable --no-install-workspace --package software-e2e-api
COPY libs/src libs/src
COPY services/api/src services/api/src
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-editable --package software-e2e-api


FROM builder AS worker-builder
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-editable --no-install-workspace --package software-e2e-worker
COPY libs/src libs/src
COPY services/worker/src services/worker/src
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-editable --package software-e2e-worker


FROM python:${PYTHON_VERSION}-slim AS runtime

RUN groupadd --system app && useradd --system --gid app --no-create-home app

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /app
USER app


FROM runtime AS worker
COPY --from=worker-builder --chown=app:app /app/.venv /app/.venv
CMD ["python", "-m", "software_e2e.worker"]


FROM runtime AS api
COPY --from=api-builder --chown=app:app /app/.venv /app/.venv
EXPOSE 8000
# Uvicorn honours X-Forwarded-* only from FORWARDED_ALLOW_IPS (default
# 127.0.0.1). Set it at deploy time to the proxy / load balancer address or
# CIDR, e.g. `-e FORWARDED_ALLOW_IPS=10.0.0.0/8`. Never `*` unless only the
# proxy can reach this container.
CMD ["uvicorn", "software_e2e.api.server:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]
