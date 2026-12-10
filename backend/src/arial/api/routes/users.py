"""GET /api/v1/users: the seed users for the shell page. Roles and switching arrive in F1."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select

from arial.adapters.db.models import User
from arial.api.deps import SessionDep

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
