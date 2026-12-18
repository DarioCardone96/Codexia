"""The LLM port (Ports and Adapters).

Agents talk to a language model only through `LlmProvider`. Which model answers
(a local Ollama model, a remote API, the fake one used in tests) is hidden behind
an adapter in app/integrations/llm, so models can be swapped and compared without
touching the agents.
"""

from dataclasses import dataclass, field
from typing import Protocol


@dataclass(frozen=True)
class LlmRequest:
    role: str  # which agent is asking: "game_master", "challenge_designer" or "evaluator"
    system: str  # the fixed instructions of the agent
    prompt: str  # the request for this turn
    json_schema: dict  # the JSON structure the answer must follow
    temperature: float = 0.7
    # Plain facts about the request. Real models ignore them; the mock provider uses them to answer.
    facts: dict = field(default_factory=dict)


@dataclass(frozen=True)
class LlmResponse:
    text: str
    provider: str
    model: str


class LlmError(Exception):
    """The provider did not produce an answer (down, too slow, malformed reply)."""


class LlmProvider(Protocol):
    name: str
    model: str

    def generate(self, request: LlmRequest) -> LlmResponse: ...
