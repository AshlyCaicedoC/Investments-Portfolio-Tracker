import logging

LOG_FILE = "portfolio_tracker.log"


def configure_logging() -> None:
    # Logs go to a file so the user's screen only shows what they need to see.
    # Both entry points (the CLI and the api server) call this once, when they start.
    logging.basicConfig(
        filename=LOG_FILE,
        level=logging.INFO,
        format="%(asctime)s %(levelname)-8s %(name)s: %(message)s",
        encoding="utf-8",
    )
