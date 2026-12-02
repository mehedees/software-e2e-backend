from fastapi import status

from software_e2e.api.core.dependencies import AppResources
from software_e2e.api.core.errors.api_exception import APIException
from software_e2e.api.core.schema.response import APIResponse, DataEmpty, ErrorDetail
from software_e2e.api.routers.common.dto import ReadyStatusResponseData


class ApplicationStatusViews:
    @staticmethod
    async def live() -> APIResponse[DataEmpty]:
        return APIResponse(data=DataEmpty())

    @staticmethod
    async def ready(resources: AppResources) -> APIResponse[ReadyStatusResponseData]:
        # Failure details are logged by check_health, not returned.
        health = await resources.check_health()
        failed = [name for name, ok in health.items() if not ok]
        if failed:
            raise APIException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                code="NOT_READY",
                errors=[
                    ErrorDetail(field=name, message="unavailable") for name in failed
                ],
            )
        return APIResponse(
            data=ReadyStatusResponseData(dependencies=dict.fromkeys(health, "ok"))
        )
