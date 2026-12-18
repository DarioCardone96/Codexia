"""Composition root: the one place where the concrete parts are plugged into the orchestrator."""

from functools import lru_cache

from app.config import get_settings
from app.domain.fallback_content import CuratedStoryteller, FallbackChallengeSource, TemplateFeedbackWriter
from app.integrations.database import session_factory
from app.integrations.persistence.unit_of_work import UnitOfWork
from app.integrations.sandbox.docker_runner import DockerSandboxRunner
from app.orchestration.orchestrator import GameOrchestrator


@lru_cache
def get_orchestrator() -> GameOrchestrator:
    settings = get_settings()
    return GameOrchestrator(
        unit_of_work=lambda: UnitOfWork(session_factory),
        challenge_source=FallbackChallengeSource(),
        storyteller=CuratedStoryteller(),
        feedback_writer=TemplateFeedbackWriter(),
        sandbox=DockerSandboxRunner(image=settings.sandbox_image, timeout_seconds=settings.sandbox_timeout_seconds),
    )
