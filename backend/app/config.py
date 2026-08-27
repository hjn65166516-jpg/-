"""Environment-based application configuration."""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from typing import Mapping


_LOG_LEVELS = frozenset(logging.getLevelNamesMapping())


def _read_non_empty(
    environment: Mapping[str, str], name: str, default: str
) -> str:
    value = environment.get(name, default).strip()
    if not value:
        raise ValueError(f"{name} must not be empty")
    return value


@dataclass(frozen=True, slots=True)
class Settings:
    """Generic settings needed by the bootstrap application."""

    app_name: str
    environment: str
    log_level: str

    @classmethod
    def from_environment(
        cls, environment: Mapping[str, str] | None = None
    ) -> "Settings":
        source = os.environ if environment is None else environment
        log_level = _read_non_empty(
            source, "WONDER_QUEST_LOG_LEVEL", "INFO"
        ).upper()
        if log_level not in _LOG_LEVELS:
            raise ValueError(
                "WONDER_QUEST_LOG_LEVEL must be a standard logging level name"
            )

        return cls(
            app_name=_read_non_empty(
                source, "WONDER_QUEST_APP_NAME", "wonder-quest"
            ),
            environment=_read_non_empty(
                source, "WONDER_QUEST_ENVIRONMENT", "development"
            ),
            log_level=log_level,
        )


def get_settings() -> Settings:
    """Load a fresh settings object from the current process environment."""

    return Settings.from_environment()
