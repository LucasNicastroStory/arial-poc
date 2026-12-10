"""Request-scoped dependencies: session, clock, acting user, permissions, idempotency."""

from __future__ import annotations

import hashlib
import uuid
from collections.abc import Callable, Iterator
from typing import Annotated

from fastapi import Depends, Header, Request
from sqlalchemy import Engine
from sqlalchemy.orm import Session
from starlette.datastructures import UploadFile as StarletteUploadFile

from arial.adapters.clock.settings import SettingsClock
from arial.adapters.db.models import User
from arial.adapters.db.session import get_engine
from arial.adapters.probes import MailpitProbe
from arial.api.idempotency import Idempotency
from arial.application.errors import Forbidden, NotFound, Unauthenticated
from arial.application.permissions import Action, allowed
from arial.application.ports import Clock
from arial.bootstrap import Container, container
from arial.config import Settings, get_settings


def container_dep() -> Container:
    return container()


def settings_dep() -> Settings:
    return get_settings()


def engine_dep() -> Engine:
    return get_engine()


def session_dep(engine: Annotated[Engine, Depends(engine_dep)]) -> Iterator[Session]:
    """One session per request. Routes commit explicitly; anything uncommitted rolls back."""
    with Session(engine, expire_on_commit=False) as session:
        yield session


def clock_dep(
    engine: Annotated[Engine, Depends(engine_dep)],
    settings: Annotated[Settings, Depends(settings_dep)],
) -> Clock:
    return SettingsClock(engine, settings.arial_as_of_date)


def mail_probe_dep(settings: Annotated[Settings, Depends(settings_dep)]) -> MailpitProbe:
    return MailpitProbe(settings.mailpit_url)


def request_id_dep(request: Request) -> str:
    return request.headers.get("X-Request-Id") or uuid.uuid4().hex


def current_user(
    session: Annotated[Session, Depends(session_dep)],
    settings: Annotated[Settings, Depends(settings_dep)],
    x_user_id: Annotated[str | None, Header()] = None,
) -> User:
    """The acting user (FR-905). Demo mode only: there is no other sign-in in the POC."""
    if not settings.arial_demo_mode:
        raise Unauthenticated("Sign-in is not available outside demo mode in this POC.")
    if not x_user_id:
        raise Unauthenticated("Choose a demo user: the X-User-Id header is missing.")
    user = session.get(User, x_user_id)
    if user is None:
        raise Unauthenticated(f"Unknown user {x_user_id!r}.")
    return user


def require(action: Action) -> Callable[..., User]:
    """Route dependency: the acting user, if their role allows `action` (FR-903)."""

    def check(user: Annotated[User, Depends(current_user)]) -> User:
        if not allowed(user.role, action):
            raise Forbidden(f"The {user.role} role cannot do this ({action.value}).")
        return user

    return check


def demo_only(settings: Annotated[Settings, Depends(settings_dep)]) -> None:
    if not settings.arial_demo_mode:
        raise NotFound("Only available in demo mode.")


async def idempotency_dep(
    request: Request,
    session: Annotated[Session, Depends(session_dep)],
    user: Annotated[User, Depends(current_user)],
    idempotency_key: Annotated[str | None, Header(max_length=200)] = None,
) -> Idempotency:
    if request.headers.get("content-type", "").startswith("multipart/form-data"):
        body = await _form_fingerprint(request)
    else:
        body = await request.body()
    return Idempotency(session, user.id, idempotency_key, request.method, request.url.path, body)


async def _form_fingerprint(request: Request) -> bytes:
    """Multipart bodies are parsed by FastAPI first; fingerprint the parsed form instead."""
    digest = hashlib.sha256()
    form = await request.form()
    for name, value in sorted(form.multi_items(), key=lambda kv: kv[0]):
        digest.update(name.encode() + b"=")
        if isinstance(value, StarletteUploadFile):
            data = await value.read()
            await value.seek(0)
            digest.update((value.filename or "").encode() + b":" + data)
        else:
            digest.update(str(value).encode())
    return digest.digest()


SettingsDep = Annotated[Settings, Depends(settings_dep)]
EngineDep = Annotated[Engine, Depends(engine_dep)]
SessionDep = Annotated[Session, Depends(session_dep)]
ClockDep = Annotated[Clock, Depends(clock_dep)]
MailProbeDep = Annotated[MailpitProbe, Depends(mail_probe_dep)]
ContainerDep = Annotated[Container, Depends(container_dep)]
UserDep = Annotated[User, Depends(current_user)]
IdemDep = Annotated[Idempotency, Depends(idempotency_dep)]
RequestIdDep = Annotated[str, Depends(request_id_dep)]
