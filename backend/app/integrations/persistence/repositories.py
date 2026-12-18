"""Repositories (Repository pattern): the only place that knows how records are queried."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.integrations.persistence.models import ChallengeRecord, SessionRecord, SubmissionRecord


class RecordNotFound(Exception):
    pass


class SessionRepository:
    def __init__(self, db: Session):
        self._db = db

    def add(self, record: SessionRecord) -> None:
        self._db.add(record)

    def get(self, session_id: str, for_update: bool = False) -> SessionRecord:
        """Load a session. With for_update=True the row is locked until the transaction ends,
        so two requests cannot change the same session at the same time."""
        query = select(SessionRecord).where(SessionRecord.id == session_id)
        if for_update:
            query = query.with_for_update()
        record = self._db.scalars(query).first()
        if record is None:
            raise RecordNotFound(f"session {session_id} not found")
        return record

    def ids_in_state(self, state: str) -> list[str]:
        return list(self._db.scalars(select(SessionRecord.id).where(SessionRecord.state == state)).all())


class ChallengeRepository:
    def __init__(self, db: Session):
        self._db = db

    def add(self, record: ChallengeRecord) -> None:
        self._db.add(record)

    def get(self, challenge_id: str) -> ChallengeRecord:
        record = self._db.get(ChallengeRecord, challenge_id)
        if record is None:
            raise RecordNotFound(f"challenge {challenge_id} not found")
        return record

    def keys_for_session(self, session_id: str) -> set[str]:
        query = select(ChallengeRecord.key).where(ChallengeRecord.session_id == session_id)
        return set(self._db.scalars(query).all())


class SubmissionRepository:
    def __init__(self, db: Session):
        self._db = db

    def add(self, record: SubmissionRecord) -> None:
        self._db.add(record)

    def get(self, submission_id: str) -> SubmissionRecord:
        record = self._db.get(SubmissionRecord, submission_id)
        if record is None:
            raise RecordNotFound(f"submission {submission_id} not found")
        return record

    def find_by_key(self, session_id: str, idempotency_key: str) -> SubmissionRecord | None:
        query = select(SubmissionRecord).where(
            SubmissionRecord.session_id == session_id,
            SubmissionRecord.idempotency_key == idempotency_key,
        )
        return self._db.scalars(query).first()

    def latest_for_challenge(self, challenge_id: str) -> SubmissionRecord | None:
        query = (
            select(SubmissionRecord)
            .where(SubmissionRecord.challenge_id == challenge_id)
            .order_by(SubmissionRecord.created_at.desc())
        )
        return self._db.scalars(query).first()

    def list_unfinished(self) -> list[SubmissionRecord]:
        query = select(SubmissionRecord).where(SubmissionRecord.status.in_(("queued", "running")))
        return list(self._db.scalars(query).all())
