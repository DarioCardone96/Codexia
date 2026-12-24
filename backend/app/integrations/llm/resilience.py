"""Retry with backoff + Circuit Breaker around any LLM provider.

`ResilientLlmProvider` wraps another provider and exposes the same interface,
so agents do not know it is there.

- Retry: a failed call is repeated a few times, waiting a little longer each time
  (temporary glitches usually go away).
- Circuit breaker: after several failed requests in a row the "circuit opens" and,
  for a while, calls fail immediately without even reaching the provider. This
  avoids making every learner wait for timeouts when the model is clearly down.
  After the pause one trial call is let through: if it works the circuit closes again.

When a call fails here, the agents return nothing and the game uses curated content (Fallback).
"""

import time
from collections.abc import Callable

from app.agents.llm import LlmError, LlmProvider, LlmRequest, LlmResponse


class CircuitBreaker:
    def __init__(self, failure_threshold: int = 3, reset_seconds: float = 30.0, clock: Callable[[], float] = time.monotonic):
        self._failure_threshold = failure_threshold
        self._reset_seconds = reset_seconds
        self._clock = clock
        self._failures = 0
        self._opened_at: float | None = None

    @property
    def state(self) -> str:
        if self._opened_at is None:
            return "closed"
        if self._clock() - self._opened_at >= self._reset_seconds:
            return "half-open"  # the pause is over: one trial call is allowed
        return "open"

    def allows_call(self) -> bool:
        return self.state != "open"

    def record_success(self) -> None:
        self._failures = 0
        self._opened_at = None

    def record_failure(self) -> None:
        self._failures += 1
        if self._failures >= self._failure_threshold:
            self._opened_at = self._clock()


class ResilientLlmProvider:
    def __init__(
        self,
        inner: LlmProvider,
        breaker: CircuitBreaker | None = None,
        max_retries: int = 2,
        backoff_seconds: float = 0.5,
        sleep: Callable[[float], None] = time.sleep,
    ):
        self._inner = inner
        self._breaker = breaker or CircuitBreaker()
        self._max_retries = max_retries
        self._backoff_seconds = backoff_seconds
        self._sleep = sleep
        self.name = inner.name
        self.model = inner.model

    @property
    def circuit_state(self) -> str:
        return self._breaker.state

    def generate(self, request: LlmRequest) -> LlmResponse:
        if not self._breaker.allows_call():
            raise LlmError("circuit open: the provider is failing, calls are suspended for a while")

        last_error: LlmError | None = None
        for attempt in range(self._max_retries + 1):
            if attempt > 0:
                self._sleep(self._backoff_seconds * 2 ** (attempt - 1))  # 0.5s, 1s, 2s, ...
            try:
                response = self._inner.generate(request)
            except LlmError as error:
                last_error = error
                continue
            self._breaker.record_success()
            return response

        self._breaker.record_failure()
        raise LlmError(f"provider failed after {self._max_retries + 1} attempts: {last_error}")
