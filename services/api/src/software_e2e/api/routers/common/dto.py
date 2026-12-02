from pydantic import BaseModel


class ReadyStatusResponseData(BaseModel):
    status: str = "ready"
    # Each dependency's status, e.g. {"mysql": "ok", "redis": "ok"}
    dependencies: dict[str, str]
