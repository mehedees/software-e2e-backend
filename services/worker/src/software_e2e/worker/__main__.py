"""Worker entry point: `python -m software_e2e.worker`."""

import asyncio

from software_e2e.libs.core.logging import configure_logging, get_worker_logger
from software_e2e.libs.core.settings import CommonSettings, get_common_settings
from software_e2e.libs.infra.resources import open_resources
from software_e2e.worker.settings import get_settings


async def run(settings: CommonSettings) -> None:
    async with open_resources(settings):
        get_worker_logger().info("worker resources opened")
        # TODO: start the worker loop once a task framework is chosen. Its task hook
        # wraps each run in `software_e2e.libs.core.logging.task_lifecycle(...)`.


def main() -> None:
    # Read settings first so a bad config fails at startup.
    common_settings = get_common_settings()
    get_settings()
    configure_logging(common_settings)
    asyncio.run(run(common_settings))


if __name__ == "__main__":
    main()
