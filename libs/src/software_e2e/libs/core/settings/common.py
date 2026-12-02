import functools

from pydantic import Field, SecretStr, field_validator

from software_e2e.libs.core.settings.base import BaseAppSettings, package_metadata
from software_e2e.libs.core.settings.enums import DeploymentEnv, LogFormat, LogLevel


class CommonSettings(BaseAppSettings):
    """Settings shared by every service: app info, MySQL, Redis and other backing services.

    Fields are named `<RESPONSIBILITY>_<KEY>` (e.g. `MYSQL_HOST`) and read from
    the env var of the same name. There is no prefix, so a name here must never
    start with a service prefix (`API_`, `WORKER_`, ...). A few app-wide flags
    (`DEBUG`, `LOG_LEVEL`, `LOG_FORMAT`) keep their conventional unprefixed names. Settings
    only one service uses belong in that service's settings class instead.

    Read through `get_common_settings()`, not by instantiating this class.
    """

    # Project info. Defaults come from pyproject.toml via the installed package.
    PROJECT_NAME: str = Field(default_factory=lambda: package_metadata("Name"))
    PROJECT_DESCRIPTION: str = Field(
        default_factory=lambda: package_metadata("Summary")
    )
    PROJECT_VERSION: str = Field(default_factory=lambda: package_metadata("Version"))

    DEPLOYMENT_ENV: DeploymentEnv
    DEBUG: bool = False
    LOG_LEVEL: LogLevel = LogLevel.INFO
    LOG_FORMAT: LogFormat | None = None  # None: text in dev, JSON elsewhere

    MYSQL_HOST: str
    MYSQL_PORT: int = 3306
    MYSQL_USER: str
    MYSQL_PASSWORD: SecretStr
    MYSQL_DATABASE: str
    MYSQL_POOL_SIZE: int = 5
    MYSQL_MAX_OVERFLOW: int = 10
    MYSQL_POOL_RECYCLE: int = 1800  # seconds; below MySQL's wait_timeout
    MYSQL_POOL_TIMEOUT: int = 30  # seconds to wait for a free pool connection

    REDIS_HOST: str
    REDIS_PORT: int = 6379
    REDIS_PASSWORD: SecretStr | None = None
    REDIS_DB: int = 0
    REDIS_MAX_CONNECTIONS: int = 50
    REDIS_SOCKET_TIMEOUT: float = 5.0  # seconds, for connect and each command

    @field_validator("REDIS_PASSWORD", mode="before")
    @classmethod
    def _empty_password_is_none(cls, value: object) -> object:
        # `REDIS_PASSWORD=` in .env means "no password", not `AUTH ""`.
        return None if value == "" else value


@functools.cache
def get_common_settings() -> CommonSettings:
    """Return the process-wide `CommonSettings`, reading the env once."""
    return CommonSettings()
