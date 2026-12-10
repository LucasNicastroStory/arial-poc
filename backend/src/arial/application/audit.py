"""Append-only audit writing (FR-901, Constitution IV). Written in the caller's transaction."""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from arial.adapters.db.models import AuditEvent


@dataclass(frozen=True)
class Actor:
    type: str  # USER, AGENT, SYSTEM
    id: str

    @staticmethod
    def user(user_id: str) -> Actor:
        return Actor("USER", user_id)

    @staticmethod
    def system(name: str = "system") -> Actor:
        return Actor("SYSTEM", name)


SEED = Actor.system("seed")


@dataclass(frozen=True)
class AgentRun:
    agent_id: str
    model_id: str
    model_version: str
    prompt_version: str


class AuditWriter:
    """Insert and select only; the database trigger rejects updates and deletes."""

    def __init__(self, session: Session, request_id: str | None = None) -> None:
        self._session = session
        self._request_id = request_id

    def record(
        self,
        actor: Actor,
        action: str,
        *,
        entity: str,
        entity_id: str | uuid.UUID,
        intake_id: uuid.UUID | None = None,
        loan_id: uuid.UUID | None = None,
        before: dict[str, Any] | None = None,
        after: dict[str, Any] | None = None,
        agent: AgentRun | None = None,
    ) -> AuditEvent:
        event = AuditEvent(
            actor_type="AGENT" if agent else actor.type,
            actor_id=agent.agent_id if agent else actor.id,
            action=action,
            entity=entity,
            entity_id=str(entity_id),
            intake_id=intake_id,
            loan_id=loan_id,
            before=before,
            after=after,
            model_id=agent.model_id if agent else None,
            model_version=agent.model_version if agent else None,
            prompt_version=agent.prompt_version if agent else None,
            request_id=self._request_id,
        )
        self._session.add(event)
        self._session.flush()
        return event


def loan_timeline(
    session: Session, loan_id: uuid.UUID, intake_ids: Sequence[uuid.UUID]
) -> list[AuditEvent]:
    """Every event for the loan or for the intake that created it, oldest first (FR-902)."""
    conditions = [AuditEvent.loan_id == loan_id]
    if intake_ids:
        conditions.append(AuditEvent.intake_id.in_(intake_ids))
    query = select(AuditEvent).where(or_(*conditions)).order_by(AuditEvent.id)
    return list(session.scalars(query))
