"""Ports: the interfaces the orchestrator depends on.

The orchestrator knows only these contracts. Who implements them (curated content,
AI agents, a Docker sandbox, a fake used in tests) is decided when the application
is assembled, so each part can be replaced without touching the orchestrator.

Every call carries the session id, so that what happens behind a port can be
traced back to its session in the audit log.
"""

from typing import Protocol

from app.domain.challenge import ChallengeSpec, SandboxResult
from app.domain.curriculum import CurriculumObjective


class ChallengeSource(Protocol):
    def get_challenge(self, objective: CurriculumObjective, difficulty: int, used_keys: set[str], session_id: str) -> ChallengeSpec: ...


class Storyteller(Protocol):
    def introduce(self, objective: CurriculumObjective, learner_name: str, session_id: str) -> str: ...

    def conclude(self, learner_name: str) -> str: ...


class FeedbackWriter(Protocol):
    def explain(self, challenge_title: str, challenge_prompt: str, code: str, result: SandboxResult, session_id: str, reference_solution: str = "") -> str: ...


class SandboxError(Exception):
    """The sandbox itself failed (not the learner's code): the run produced no verdict."""


class SandboxRunner(Protocol):
    def run(self, solution: str, tests: str) -> SandboxResult: ...
