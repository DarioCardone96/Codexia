"""Shared test tools: an in-memory database and a fake sandbox, so tests need neither PostgreSQL nor Docker."""

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.domain.challenge import CaseOutcome, SandboxResult
from app.domain.fallback_content import CuratedStoryteller, FallbackChallengeSource, TemplateFeedbackWriter
from app.integrations.persistence.models import Base
from app.integrations.persistence.unit_of_work import UnitOfWork
from app.orchestration.orchestrator import GameOrchestrator
from app.orchestration.ports import SandboxError

PASSED = SandboxResult(status="completed", passed=2, failed=0, total=2, cases=(CaseOutcome("test_a", "passed", ""), CaseOutcome("test_b", "passed", "")))
FAILED = SandboxResult(status="completed", passed=1, failed=1, total=2, cases=(CaseOutcome("test_a", "passed", ""), CaseOutcome("test_b", "failed", "assert 1 == 2")))


class FakeSandbox:
    """Returns the results it was told to return, one per run, and remembers what it was asked to run."""

    def __init__(self):
        self.results: list[SandboxResult | Exception] = []
        self.runs: list[tuple[str, str]] = []

    def will_return(self, *results: SandboxResult | Exception) -> None:
        self.results.extend(results)

    def run(self, solution: str, tests: str) -> SandboxResult:
        self.runs.append((solution, tests))
        result = self.results.pop(0)
        if isinstance(result, Exception):
            raise result
        return result


@pytest.fixture
def sandbox() -> FakeSandbox:
    return FakeSandbox()


@pytest.fixture
def db_factory() -> sessionmaker:
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine, expire_on_commit=False)


@pytest.fixture
def orchestrator(sandbox: FakeSandbox, db_factory: sessionmaker) -> GameOrchestrator:
    return GameOrchestrator(
        unit_of_work=lambda: UnitOfWork(db_factory),
        challenge_source=FallbackChallengeSource(),
        storyteller=CuratedStoryteller(),
        feedback_writer=TemplateFeedbackWriter(),
        sandbox=sandbox,
    )


__all__ = ["FAILED", "PASSED", "FakeSandbox", "SandboxError"]
