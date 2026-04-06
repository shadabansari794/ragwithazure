from __future__ import annotations

import argparse
import logging
import time

from rag_app.app_container import AppContainer

logger = logging.getLogger(__name__)


def run_once(container: AppContainer) -> int:
    return container.service_bus.consume_ingestion_messages(
        handler=container.ingestion_service.process_message,
        max_messages=1,
        wait_time_seconds=5,
    )


def run_forever(container: AppContainer, poll_interval_seconds: int = 2) -> None:
    while True:
        processed = container.service_bus.consume_ingestion_messages(
            handler=container.ingestion_service.process_message,
            max_messages=5,
            wait_time_seconds=10,
        )
        if processed == 0:
            time.sleep(poll_interval_seconds)


def main() -> None:
    parser = argparse.ArgumentParser(description="Service Bus ingestion worker")
    parser.add_argument("--once", action="store_true", help="Process at most one message and exit")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO)
    container = AppContainer()
    container.warm_up()

    if args.once:
        processed = run_once(container)
        logger.info("Processed messages: %s", processed)
        return

    run_forever(container)


if __name__ == "__main__":
    main()
