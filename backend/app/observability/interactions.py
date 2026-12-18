"""Audit record of one exchange with an agent, and the port used to store it."""

from dataclasses import dataclass, field
from typing import Protocol


@dataclass(frozen=True)
class AgentInteraction:
    session_id: str
    role: str  # which agent
    provider: str
    model: str
    prompt_version: str
    attempt: int  # 1 = first try, 2 = regeneration
    outcome: str  # "accepted", "rejected", "error" or "fallback"
    latency_ms: int = 0
    failed_check: str | None = None  # which guardrail stopped it
    reasons: list[str] = field(default_factory=list)
    response_excerpt: str = ""


class InteractionLog(Protocol):
    def record(self, interaction: AgentInteraction) -> None: ...


class NullInteractionLog:
    """Stores nothing. Used where no audit trail is needed."""

    def record(self, interaction: AgentInteraction) -> None:
        pass
