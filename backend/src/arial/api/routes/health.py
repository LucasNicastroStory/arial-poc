"""GET /api/v1/health (FR-004). Always 200 while the service runs; a down dependency is reported."""

from __future__ import annotations

import datetime as dt
from typing import Literal

from fastapi import APIRouter
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel

from arial.adapters.probes import database_up
from arial.api.deps import ClockDep, EngineDep, MailProbeDep, SettingsDep

router = APIRouter(tags=["system"])

UpDown = Literal["up", "down"]


class Components(BaseModel):
    database: UpDown
    mail: UpDown


class Health(BaseModel):
    status: Literal["ok", "degraded"]
    components: Components
    version: str
    as_of: dt.date


@router.get("/health", response_model=Health)
async def health(
    engine: EngineDep, mail: MailProbeDep, clock: ClockDep, settings: SettingsDep
) -> Health:
    db_ok = await run_in_threadpool(database_up, engine)
    mail_ok = await run_in_threadpool(mail.up)
    return Health(
        status="ok" if db_ok and mail_ok else "degraded",
        components=Components(database="up" if db_ok else "down", mail="up" if mail_ok else "down"),
        version=settings.app_version,
        as_of=clock.today(),
    )
