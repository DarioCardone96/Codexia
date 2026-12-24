"""Learner progress, kept up to date by an observer.

ProgressObserver listens to the game events and maintains one row per session and
curriculum objective: how many challenges, attempts and hints, and whether the
objective was solved. It is a *read model* for the teacher view: the authoritative
game state stays in the session, owned by the orchestrator, and nothing here can
change the outcome of a turn.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.domain.curriculum import CURRICULUM
from app.integrations.persistence.models import ProgressRecord, SessionRecord
from app.observability.events import GameEvent, GameObserver


class ProgressObserver(GameObserver):
    def __init__(self, session_factory: sessionmaker[Session]):
        self._session_factory = session_factory

    def on_game_event(self, event: GameEvent) -> None:
        objective_id = event.payload.get("objective_id")
        if event.type not in ("ChallengePublished", "HintRevealed", "AttemptEvaluated") or not objective_id:
            return
        with self._session_factory() as db:
            row = db.scalars(
                select(ProgressRecord).where(ProgressRecord.session_id == event.session_id, ProgressRecord.objective_id == objective_id)
            ).first()
            if row is None:
                row = ProgressRecord(
                    session_id=event.session_id, objective_id=objective_id,
                    challenges_seen=0, attempts=0, hints_used=0, solved=False, highest_difficulty_solved=0,
                )
                db.add(row)

            if event.type == "ChallengePublished":
                row.challenges_seen += 1
            elif event.type == "HintRevealed":
                row.hints_used += 1
            elif event.type == "AttemptEvaluated":
                row.attempts += 1
                if event.payload.get("passed"):
                    row.solved = True
                    row.highest_difficulty_solved = max(row.highest_difficulty_solved, event.payload.get("difficulty", 0))
            row.updated_at = event.timestamp
            db.commit()


class ProgressReader:
    """Queries for the teacher view."""

    def __init__(self, session_factory: sessionmaker[Session]):
        self._session_factory = session_factory

    def overview(self, limit: int = 100) -> list[dict]:
        """The most recent sessions, each with its progress on every curriculum objective."""
        with self._session_factory() as db:
            sessions = db.scalars(select(SessionRecord).order_by(SessionRecord.updated_at.desc()).limit(limit)).all()
            rows = db.scalars(select(ProgressRecord).where(ProgressRecord.session_id.in_([s.id for s in sessions]))).all()
            by_session: dict[str, dict[str, ProgressRecord]] = {}
            for row in rows:
                by_session.setdefault(row.session_id, {})[row.objective_id] = row
            return [self._describe(session, by_session.get(session.id, {})) for session in sessions]

    def session(self, session_id: str) -> dict | None:
        with self._session_factory() as db:
            session = db.get(SessionRecord, session_id)
            if session is None:
                return None
            rows = db.scalars(select(ProgressRecord).where(ProgressRecord.session_id == session_id)).all()
            return self._describe(session, {row.objective_id: row for row in rows})

    @staticmethod
    def _describe(session: SessionRecord, progress: dict[str, ProgressRecord]) -> dict:
        objectives = []
        for objective in CURRICULUM:
            row = progress.get(objective.id)
            objectives.append({
                "objective_id": objective.id,
                "title": objective.title,
                "room": objective.room,
                "challenges_seen": row.challenges_seen if row else 0,
                "attempts": row.attempts if row else 0,
                "hints_used": row.hints_used if row else 0,
                "solved": row.solved if row else False,
                "highest_difficulty_solved": row.highest_difficulty_solved if row else 0,
            })
        return {
            "session_id": session.id,
            "learner_name": session.learner_name,
            "state": session.state,
            "floor": min(session.objective_index + 1, len(CURRICULUM)),
            "floors_total": len(CURRICULUM),
            "started_at": session.created_at.isoformat(),
            "updated_at": session.updated_at.isoformat(),
            "objectives": objectives,
        }
