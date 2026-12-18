"""Observer pattern: the orchestrator announces what happened, observers react.

After every state change the orchestrator publishes a GameEvent. Whoever is
subscribed (audit trail, metrics) receives it. The orchestrator does not know
who is listening, so a new consumer can be added without touching it.

Observers are side reactions: if one of them fails, the error is logged and the
game goes on. They can never change the outcome of a turn.
"""

import logging
from abc import ABC, abstractmethod
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timezone

logger = logging.getLogger("codexia.events")


@dataclass(frozen=True)
class GameEvent:
    type: str  # e.g. "ChallengePublished", "AttemptEvaluated", "SessionCompleted"
    session_id: str
    payload: dict = field(default_factory=dict)  # only the minimum data needed: no code, no names
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class GameObserver(ABC):
    @abstractmethod
    def on_game_event(self, event: GameEvent) -> None: ...


class EventPublisher:
    def __init__(self) -> None:
        self._observers: list[GameObserver] = []

    def subscribe(self, observer: GameObserver) -> None:
        self._observers.append(observer)

    def unsubscribe(self, observer: GameObserver) -> None:
        self._observers.remove(observer)

    def publish(self, event: GameEvent) -> None:
        for observer in list(self._observers):
            try:
                observer.on_game_event(event)
            except Exception:  # an observer must never break the game flow
                logger.exception("observer %s failed on event %s", type(observer).__name__, event.type)


class MetricsObserver(GameObserver):
    """Keeps simple counters in memory (they restart with the backend)."""

    def __init__(self) -> None:
        self.counters: Counter[str] = Counter()

    def on_game_event(self, event: GameEvent) -> None:
        self.counters[f"events.{event.type}"] += 1
        if event.type == "ChallengePublished":
            self.counters[f"challenges.{event.payload.get('source', 'unknown')}"] += 1
        elif event.type == "AttemptEvaluated":
            self.counters["attempts.passed" if event.payload.get("passed") else "attempts.failed"] += 1

    def snapshot(self) -> dict[str, int]:
        return dict(sorted(self.counters.items()))
