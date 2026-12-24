"""Composition root: the one place where the concrete parts are chosen and plugged together.

Reading this file top to bottom shows how the system is assembled:
LLM provider -> agents (with their guardrails) -> fallbacks -> observers -> orchestrator.
"""

from functools import lru_cache

from app.agents.challenge_designer import ChallengeDesignerAgent
from app.agents.evaluator import EvaluatorAgent
from app.agents.game_master import GameMasterAgent
from app.agents.llm import LlmProvider
from app.agents.with_fallback import AgentChallengeSource, AgentFeedbackWriter, AgentStoryteller
from app.config import Settings, get_settings
from app.domain.fallback_content import CuratedStoryteller, FallbackChallengeSource, TemplateFeedbackWriter
from app.integrations.database import session_factory
from app.integrations.llm.mock import MockLlmProvider
from app.integrations.llm.ollama import OllamaAdapter
from app.integrations.llm.resilience import ResilientLlmProvider
from app.integrations.persistence.audit import AuditObserver, AuditReader, DatabaseInteractionLog
from app.integrations.persistence.progress import ProgressObserver, ProgressReader
from app.integrations.persistence.unit_of_work import UnitOfWork
from app.integrations.sandbox.docker_runner import DockerSandboxRunner
from app.observability.events import EventPublisher, MetricsObserver
from app.orchestration.orchestrator import GameOrchestrator


def build_llm_provider(settings: Settings, model: str | None = None) -> LlmProvider:
    """Choose the adapter named in the configuration. Adding a provider means adding a branch here.

    `model` overrides the default model: it is how the text agents get a model that writes better Italian.
    """
    if settings.llm_provider == "mock":
        return MockLlmProvider()
    if settings.llm_provider == "ollama":
        adapter = OllamaAdapter(settings.ollama_base_url, model or settings.ollama_model, settings.llm_timeout_seconds)
        return ResilientLlmProvider(adapter)
    raise ValueError(f"unknown LLM_PROVIDER '{settings.llm_provider}' (use 'mock' or 'ollama')")


@lru_cache
def get_metrics() -> MetricsObserver:
    return MetricsObserver()


@lru_cache
def get_audit_reader() -> AuditReader:
    return AuditReader(session_factory)


@lru_cache
def get_progress_reader() -> ProgressReader:
    return ProgressReader(session_factory)


@lru_cache
def get_llm_provider() -> LlmProvider:
    """The model that writes code: used by the Challenge Designer."""
    return build_llm_provider(get_settings())


@lru_cache
def get_text_llm_provider() -> LlmProvider:
    """The model that writes Italian prose: used by the Game Master and the Evaluator.

    Each agent only knows the LlmProvider interface, so giving two agents a different model
    is a choice made here and nowhere else.
    """
    settings = get_settings()
    if not settings.ollama_text_model or settings.ollama_text_model == settings.ollama_model:
        return get_llm_provider()
    return build_llm_provider(settings, settings.ollama_text_model)


@lru_cache
def get_orchestrator() -> GameOrchestrator:
    settings = get_settings()
    code_llm = get_llm_provider()
    text_llm = get_text_llm_provider()
    sandbox = DockerSandboxRunner(image=settings.sandbox_image, timeout_seconds=settings.sandbox_timeout_seconds)
    interaction_log = DatabaseInteractionLog(session_factory)

    events = EventPublisher()
    events.subscribe(AuditObserver(session_factory))
    events.subscribe(ProgressObserver(session_factory))
    events.subscribe(get_metrics())

    return GameOrchestrator(
        unit_of_work=lambda: UnitOfWork(session_factory),
        challenge_source=AgentChallengeSource(
            ChallengeDesignerAgent(code_llm, interaction_log, sandbox), FallbackChallengeSource(), interaction_log
        ),
        storyteller=AgentStoryteller(GameMasterAgent(text_llm, interaction_log), CuratedStoryteller(), interaction_log),
        feedback_writer=AgentFeedbackWriter(EvaluatorAgent(text_llm, interaction_log), TemplateFeedbackWriter(), interaction_log),
        sandbox=sandbox,
        events=events,
    )
