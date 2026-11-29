import builtins

from software_e2e.api.core.schema.response import APIResponse


class GeneralConfigViews:
    @staticmethod
    def list() -> APIResponse[builtins.list[dict]]:
        return APIResponse(data=[{"dummy_config_key": "dummy value"}])

    @staticmethod
    def detail(config_key: str) -> APIResponse[dict]:
        return APIResponse(
            data={"key": f"{config_key}", "type": "type", "value": "value"}
        )
