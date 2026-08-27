"""Standard-library logging setup for the application process."""

from __future__ import annotations

import logging

from backend.app.config import Settings


def configure_logging(settings: Settings) -> None:
    """Initialize root logging with the configured severity."""

    logging.basicConfig(
        level=settings.log_level,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    logging.getLogger().setLevel(settings.log_level)
