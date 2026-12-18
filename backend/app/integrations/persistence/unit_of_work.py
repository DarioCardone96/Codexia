"""Unit of Work: groups all the changes of one step into a single database transaction.

Usage:
    with unit_of_work() as uow:
        session = uow.sessions.get(session_id, for_update=True)
        ...
        uow.commit()

Either everything inside the block is saved (commit) or nothing is: leaving the
block without calling commit(), for example because of an exception, rolls back.
"""

from sqlalchemy.orm import Session, sessionmaker

from app.integrations.persistence.repositories import ChallengeRepository, SessionRepository, SubmissionRepository


class UnitOfWork:
    def __init__(self, session_factory: sessionmaker[Session]):
        self._session_factory = session_factory

    def __enter__(self) -> "UnitOfWork":
        self._db = self._session_factory()
        self.sessions = SessionRepository(self._db)
        self.challenges = ChallengeRepository(self._db)
        self.submissions = SubmissionRepository(self._db)
        return self

    def __exit__(self, exc_type, exc, traceback) -> None:
        self._db.rollback()  # does nothing if commit() was already called
        self._db.close()

    def commit(self) -> None:
        self._db.commit()
