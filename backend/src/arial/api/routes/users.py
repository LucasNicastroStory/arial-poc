"""Users: the demo user list for the switcher, and the acting user (FR-905)."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select

from arial.adapters.db.models import User
from arial.api.deps import SessionDep, SettingsDep, UserDep
from arial.api.schemas import MeOut
from arial.application.permissions import actions_for

router = APIRouter(tags=["users"])


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    role: Literal["ops_analyst", "rm", "collections", "credit_officer", "auditor"]
    email: str
    phone: str | None


@router.get("/users", response_model=list[UserOut])
def list_users(session: SessionDep) -> list[UserOut]:
    users = session.scalars(select(User).order_by(User.id)).all()
    return [UserOut.model_validate(u) for u in users]


@router.get("/me", response_model=MeOut)
def me(user: UserDep, settings: SettingsDep) -> MeOut:
    """The acting user and the actions their role allows (FR-905)."""
    return MeOut(
        id=user.id,
        name=user.name,
        role=user.role,
        email=user.email,
        actions=actions_for(user.role),
        demo_mode=settings.arial_demo_mode,
    )
