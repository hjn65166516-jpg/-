"""Strict verification-result contract."""

from __future__ import annotations

from typing import Literal
from uuid import UUID

from backend.app.domain.base import Confidence, StrictDomainModel
from backend.app.domain.constants import SCHEMA_VERSION
from backend.app.domain.enums import VerificationMethod, VerifyStatus
from backend.app.domain.evidence import DerivedEvidence


class VerifyResult(StrictDomainModel):
    schema_version: Literal[SCHEMA_VERSION]
    quest_id: UUID
    status: VerifyStatus
    method: VerificationMethod
    confidence: Confidence | None
    evidence: DerivedEvidence

