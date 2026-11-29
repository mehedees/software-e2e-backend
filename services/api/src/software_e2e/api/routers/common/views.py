from software_e2e.api.core.schema.response import APIResponse, DataEmpty
from software_e2e.api.routers.common.dto import ReadyStatusResponseData


class ApplicationStatusViews:
    @staticmethod
    async def live() -> APIResponse[DataEmpty]:
        return APIResponse(data=DataEmpty())

    @staticmethod
    async def ready() -> APIResponse[ReadyStatusResponseData]:
        # asyncio.gather dependency statuses
        return APIResponse(data=ReadyStatusResponseData())
