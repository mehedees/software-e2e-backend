"""Worker entry point: `python -m software_e2e.worker`."""

from software_e2e.libs.core.logging import configure_logging
from software_e2e.libs.core.settings import get_common_settings
from software_e2e.worker.settings import get_settings


def main() -> None:
    # Read settings first so a bad config fails at startup.
    common_settings = get_common_settings()
    get_settings()
    configure_logging(common_settings)
    # TODO: start the worker loop once a task framework is chosen. Its task hook
    # wraps each run in `software_e2e.libs.core.logging.task_lifecycle(...)`.


if __name__ == "__main__":
    main()
