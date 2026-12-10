"""Composition root: the only place the API wires adapters to ports."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from arial.adapters.clock.configured import ConfiguredClock
from arial.adapters.db.session import get_engine
from arial.adapters.probes import MailpitProbe
from arial.application.ports import Clock
from arial.config import Settings, get_settings


def settings_dep() -> Settings:
    return get_settings()


def engine_dep() -> Engine:
    return get_engine()


def session_dep(engine: Annotated[Engine, Depends(engine_dep)]) -> Iterator[Session]:
    with Session(engine, expire_on_commit=False) as session:
        yield session


def clock_dep(settings: Annotated[Settings, Depends(settings_dep)]) -> Clock:
    return ConfiguredClock(settings)


def mail_probe_dep(settings: Annotated[Settings, Depends(settings_dep)]) -> MailpitProbe:
    return MailpitProbe(settings.mailpit_url)


SettingsDep = Annotated[Settings, Depends(settings_dep)]
EngineDep = Annotated[Engine, Depends(engine_dep)]
SessionDep = Annotated[Session, Depends(session_dep)]
ClockDep = Annotated[Clock, Depends(clock_dep)]
MailProbeDep = Annotated[MailpitProbe, Depends(mail_probe_dep)]
