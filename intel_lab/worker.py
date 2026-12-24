"""Background process that works through the queue of runs.

Run with: ``python -m intel_lab.worker``
"""

import logging
import time

from prometheus_client import start_http_server

from intel_lab.core.config import get_settings
from intel_lab.core.logging import configure_logging
from intel_lab.jobs.queue import fail_abandoned_runs, prepare_run_counters, run_next

METRICS_PORT = 9100
IDLE_SECONDS = 1.0
ERROR_PAUSE_SECONDS = 5.0

logger = logging.getLogger(__name__)


def run_once() -> float:
    """Do one run and return how long to rest before the next."""
    try:
        fail_abandoned_runs()
        return 0.0 if run_next() else IDLE_SECONDS
    except Exception:
        logger.exception("The worker could not reach the queue")
        return ERROR_PAUSE_SECONDS


def main() -> None:
    """Serve metrics and work until stopped."""
    configure_logging(get_settings().log_level)
    prepare_run_counters()
    start_http_server(METRICS_PORT)
    logger.info("Worker started")
    while True:
        time.sleep(run_once())


if __name__ == "__main__":
    main()
