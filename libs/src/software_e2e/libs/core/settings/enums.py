from enum import StrEnum


class _CaseInsensitiveStrEnum(StrEnum):
    """A `StrEnum` that also accepts its values in any case (`JSON`, `info`)."""

    @classmethod
    def _missing_(cls, value: object) -> _CaseInsensitiveStrEnum | None:
        if isinstance(value, str):
            folded = value.casefold()
            for member in cls:
                if member.value.casefold() == folded:
                    return member
        return None


class DeploymentEnv(_CaseInsensitiveStrEnum):
    """Where a service is deployed. Read from `DEPLOYMENT_ENV`."""

    DEV = "dev"
    SIT = "sit"
    UAT = "uat"
    PROD = "prod"


class LogLevel(_CaseInsensitiveStrEnum):
    """Log level names, matching the stdlib `logging` names. Read from `LOG_LEVEL`,
    in any case."""

    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class LogFormat(_CaseInsensitiveStrEnum):
    """Log output format. Read from `LOG_FORMAT`, in any case; unset means text in
    dev, JSON elsewhere."""

    JSON = "json"
    TEXT = "text"
