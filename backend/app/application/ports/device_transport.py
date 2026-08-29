"""Semantic device-action delivery boundary."""

from __future__ import annotations

from typing import Protocol

from backend.app.domain import DeviceAction


class DeviceTransport(Protocol):
    """Deliver a Domain action without exposing device transport details."""

    async def send_action(self, action: DeviceAction) -> None:
        """Deliver one semantic action to the device boundary."""
        ...

