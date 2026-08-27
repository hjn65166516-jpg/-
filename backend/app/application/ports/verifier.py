"""Quest verification boundary."""

from __future__ import annotations

from typing import Protocol

from backend.app.domain import DerivedEvidence, Quest, VerifyResult


class VerifierPort(Protocol):
    """Produce a semantic result without owning authoritative state."""

    async def verify(
        self,
        quest: Quest,
        evidence: DerivedEvidence,
    ) -> VerifyResult:
        """Verify derived evidence against a Domain Quest."""
        ...

