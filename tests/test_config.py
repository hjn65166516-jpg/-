from __future__ import annotations

import pytest

from backend.app.config import Settings, get_settings


def test_configuration_uses_safe_defaults() -> None:
    settings = Settings.from_environment({})

    assert settings.app_name == "wonder-quest"
    assert settings.environment == "development"
    assert settings.log_level == "INFO"


def test_configuration_reads_supported_environment_variables() -> None:
    settings = Settings.from_environment(
        {
            "WONDER_QUEST_APP_NAME": "wonder-quest-local",
            "WONDER_QUEST_ENVIRONMENT": "test",
            "WONDER_QUEST_LOG_LEVEL": "debug",
        }
    )

    assert settings.app_name == "wonder-quest-local"
    assert settings.environment == "test"
    assert settings.log_level == "DEBUG"


def test_get_settings_reads_the_process_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("WONDER_QUEST_APP_NAME", "wonder-quest-process")
    monkeypatch.setenv("WONDER_QUEST_ENVIRONMENT", "test")
    monkeypatch.setenv("WONDER_QUEST_LOG_LEVEL", "warning")

    settings = get_settings()

    assert settings.app_name == "wonder-quest-process"
    assert settings.environment == "test"
    assert settings.log_level == "WARNING"


def test_configuration_rejects_an_unknown_log_level() -> None:
    with pytest.raises(ValueError, match="standard logging level"):
        Settings.from_environment({"WONDER_QUEST_LOG_LEVEL": "verbose"})
