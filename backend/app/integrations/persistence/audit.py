"""Audit trail stored in the database: game events and agent interactions.

Every record is also written as one JSON line on the backend log.
Audit code never raises: a logging problem must not stop a turn.
"""

import json
import logging
from dataclasses import asdict

from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.integrations.persistence.models import AgentInteractionRecord, GameEventRecord
from app.observability.events import GameEvent, GameObserver
from app.observability.interactions import AgentInteraction

logger = logging.getLogger("codexia.audit")


class AuditObserver(GameObserver):
    """Observer that stores every game event."""

    def __init__(self, session_factory: sessionmaker[Session]):
        self._session_factory = session_factory

    def on_game_event(self, event: GameEvent) -> None:
        logger.info(json.dumps({"kind": "game_event", "type": event.type, "session_id": event.session_id, **event.payload}))
        with self._session_factory() as db:
            db.add(GameEventRecord(session_id=event.session_id, type=event.type, payload=event.payload, created_at=event.timestamp))
            db.commit()


class DatabaseInteractionLog:
    """Stores every exchange with an agent: who, which model, how long, which guardrail said no."""

    def __init__(self, session_factory: sessionmaker[Session]):
        self._session_factory = session_factory

    def record(self, interaction: AgentInteraction) -> None:
        data = asdict(interaction)
        try:
            logger.info(json.dumps({"kind": "agent_interaction", **{key: value for key, value in data.items() if key != "response_excerpt"}}))
            with self._session_factory() as db:
                db.add(AgentInteractionRecord(**data))
                db.commit()
        except Exception:
            logger.exception("could not store the agent interaction")


class AuditReader:
    """Queries used by the teacher/developer endpoints."""

    def __init__(self, session_factory: sessionmaker[Session]):
        self._session_factory = session_factory

    def session_trail(self, session_id: str) -> dict:
        with self._session_factory() as db:
            events = db.scalars(select(GameEventRecord).where(GameEventRecord.session_id == session_id).order_by(GameEventRecord.id)).all()
            interactions = db.scalars(
                select(AgentInteractionRecord).where(AgentInteractionRecord.session_id == session_id).order_by(AgentInteractionRecord.id)
            ).all()
            return {
                "events": [{"at": event.created_at.isoformat(), "type": event.type, **event.payload} for event in events],
                "agent_interactions": [
                    {
                        "at": item.created_at.isoformat(),
                        "role": item.role,
                        "provider": item.provider,
                        "model": item.model,
                        "prompt_version": item.prompt_version,
                        "attempt": item.attempt,
                        "outcome": item.outcome,
                        "latency_ms": item.latency_ms,
                        "failed_check": item.failed_check,
                        "reasons": item.reasons,
                    }
                    for item in interactions
                ],
            }

    def agent_statistics(self) -> list[dict]:
        """For each agent and outcome: how many times, and the average latency."""
        with self._session_factory() as db:
            rows = db.execute(
                select(
                    AgentInteractionRecord.role,
                    AgentInteractionRecord.outcome,
                    func.count(),
                    func.avg(AgentInteractionRecord.latency_ms),
                )
                .group_by(AgentInteractionRecord.role, AgentInteractionRecord.outcome)
                .order_by(AgentInteractionRecord.role, AgentInteractionRecord.outcome)
            ).all()
            return [{"role": role, "outcome": outcome, "count": count, "avg_latency_ms": round(latency or 0)} for role, outcome, count, latency in rows]
