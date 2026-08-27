"""Shared strict primitives for domain contracts."""

from __future__ import annotations

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from backend.app.domain.constants import MAX_TEXT_LENGTH


class StrictDomainModel(BaseModel):
    """Base class that rejects coercion and undeclared fields."""

    model_config = ConfigDict(strict=True, extra="forbid")


NonEmptyText = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=MAX_TEXT_LENGTH,
    ),
]

Confidence = Annotated[
    float,
    Field(ge=0.0, le=1.0, allow_inf_nan=False),
]

