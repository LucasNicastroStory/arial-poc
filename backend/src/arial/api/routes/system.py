"""GET /api/v1/system/as-of (FR-005)."""

from __future__ import annotations

import datetime as dt

from fastapi import APIRouter
from pydantic import BaseModel

from arial.api.deps import ClockDep

router = APIRouter(tags=["system"])


class AsOf(BaseModel):
    as_of: dt.date


@router.get("/system/as-of", response_model=AsOf)
def as_of(clock: ClockDep) -> AsOf:
    return AsOf(as_of=clock.today())
