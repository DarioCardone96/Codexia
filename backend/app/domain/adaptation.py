"""Adaptivity (Strategy pattern): what should happen after an evaluated attempt.

Each strategy is one teaching policy behind the same interface. The decision uses
only explicit, observable evidence (tests passed, attempts, hints), never an opaque
opinion of the LLM, and it can only change difficulty: the topic stays the one
fixed by the curriculum.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum

from app.domain.curriculum import MAX_DIFFICULTY, MIN_DIFFICULTY

ATTEMPTS_BEFORE_REMEDIATION = 3
HINTS_MEANING_STRUGGLE = 2


@dataclass(frozen=True)
class AttemptEvidence:
    passed: bool
    attempts: int  # attempts on the current challenge, including this one
    hints_used: int
    difficulty: int


class ActionKind(str, Enum):
    ADVANCE = "advance"  # go to the next topic
    RETRY = "retry"  # try the same challenge again
    REMEDIATE = "remediate"  # get an easier challenge on the same topic


@dataclass(frozen=True)
class NextAction:
    kind: ActionKind
    difficulty: int  # difficulty of the next challenge
    reason: str  # human-readable explanation, stored for traceability


class AdaptationStrategy(ABC):
    @abstractmethod
    def choose_next_action(self, evidence: AttemptEvidence) -> NextAction: ...


class ProgressiveChallengeStrategy(AdaptationStrategy):
    """The learner solved the challenge: move on, tuning the difficulty of the next topic."""

    def choose_next_action(self, evidence: AttemptEvidence) -> NextAction:
        if evidence.attempts == 1 and evidence.hints_used == 0:
            difficulty = min(evidence.difficulty + 1, MAX_DIFFICULTY)
            reason = "Solved at the first attempt without hints: raise the difficulty."
        elif evidence.attempts >= ATTEMPTS_BEFORE_REMEDIATION or evidence.hints_used >= HINTS_MEANING_STRUGGLE:
            difficulty = max(evidence.difficulty - 1, MIN_DIFFICULTY)
            reason = "Solved with several attempts or hints: lower the difficulty."
        else:
            difficulty = evidence.difficulty
            reason = "Solved with little help: keep the same difficulty."
        return NextAction(ActionKind.ADVANCE, difficulty, reason)


class GuidedPracticeStrategy(AdaptationStrategy):
    """The learner failed but is still within a few attempts: retry the same challenge."""

    def choose_next_action(self, evidence: AttemptEvidence) -> NextAction:
        return NextAction(ActionKind.RETRY, evidence.difficulty, "Not solved yet: retry the same challenge, hints are available.")


class RemediationStrategy(AdaptationStrategy):
    """The learner keeps failing: propose an easier challenge on the same topic."""

    def choose_next_action(self, evidence: AttemptEvidence) -> NextAction:
        if evidence.difficulty <= MIN_DIFFICULTY:
            return NextAction(ActionKind.RETRY, MIN_DIFFICULTY, "Repeated failures at the lowest difficulty: keep practising this challenge.")
        return NextAction(ActionKind.REMEDIATE, evidence.difficulty - 1, "Repeated failures: propose an easier challenge on the same topic.")


def select_strategy(evidence: AttemptEvidence) -> AdaptationStrategy:
    """Pick the policy that fits the evidence."""
    if evidence.passed:
        return ProgressiveChallengeStrategy()
    if evidence.attempts >= ATTEMPTS_BEFORE_REMEDIATION:
        return RemediationStrategy()
    return GuidedPracticeStrategy()
