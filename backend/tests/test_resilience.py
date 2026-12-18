import pytest

from app.agents.llm import LlmError, LlmRequest, LlmResponse
from app.integrations.llm.resilience import CircuitBreaker, ResilientLlmProvider

REQUEST = LlmRequest(role="game_master", system="", prompt="", json_schema={})


class FlakyProvider:
    """Fails the first `failures` calls, then answers."""

    name = "flaky"
    model = "flaky-1"

    def __init__(self, failures: int):
        self.failures = failures
        self.calls = 0

    def generate(self, request):
        self.calls += 1
        if self.calls <= self.failures:
            raise LlmError("temporary problem")
        return LlmResponse(text="ok", provider=self.name, model=self.model)


class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


def test_temporary_failures_are_retried_with_growing_pauses():
    pauses = []
    inner = FlakyProvider(failures=2)
    provider = ResilientLlmProvider(inner, max_retries=2, backoff_seconds=0.5, sleep=pauses.append)

    assert provider.generate(REQUEST).text == "ok"
    assert inner.calls == 3
    assert pauses == [0.5, 1.0]


def test_gives_up_after_the_maximum_number_of_retries():
    inner = FlakyProvider(failures=99)
    provider = ResilientLlmProvider(inner, max_retries=2, sleep=lambda seconds: None)

    with pytest.raises(LlmError):
        provider.generate(REQUEST)
    assert inner.calls == 3


def test_circuit_opens_after_repeated_failures_and_stops_calling_the_provider():
    clock = Clock()
    inner = FlakyProvider(failures=99)
    breaker = CircuitBreaker(failure_threshold=2, reset_seconds=30, clock=clock)
    provider = ResilientLlmProvider(inner, breaker, max_retries=0, sleep=lambda seconds: None)

    for _ in range(2):
        with pytest.raises(LlmError):
            provider.generate(REQUEST)
    assert provider.circuit_state == "open"

    with pytest.raises(LlmError, match="circuit open"):
        provider.generate(REQUEST)
    assert inner.calls == 2  # the third request never reached the provider


def test_circuit_closes_again_when_a_trial_call_succeeds_after_the_pause():
    clock = Clock()
    inner = FlakyProvider(failures=2)
    breaker = CircuitBreaker(failure_threshold=2, reset_seconds=30, clock=clock)
    provider = ResilientLlmProvider(inner, breaker, max_retries=0, sleep=lambda seconds: None)
    for _ in range(2):
        with pytest.raises(LlmError):
            provider.generate(REQUEST)

    clock.now = 31
    assert provider.circuit_state == "half-open"
    assert provider.generate(REQUEST).text == "ok"
    assert provider.circuit_state == "closed"
