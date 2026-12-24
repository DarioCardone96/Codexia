"""Read-only picture of a session, as returned to the API layer.

It deliberately leaves out what the learner must not see: the tests' source
code and the reference solution.
"""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class ObjectiveView:
    id: str
    title: str
    room: str
    description: str


@dataclass(frozen=True)
class ChallengeView:
    id: str
    title: str
    narrative: str
    prompt: str
    starter_code: str
    difficulty: int
    source: str
    hints_total: int
    hints_revealed: list[str]


@dataclass(frozen=True)
class CaseView:
    name: str
    outcome: str
    message: str


@dataclass(frozen=True)
class SubmissionView:
    id: str
    status: str
    code: str
    passed: bool | None
    passed_count: int
    total_count: int
    cases: list[CaseView]
    feedback: str | None
    next_action: str | None


@dataclass(frozen=True)
class SessionSnapshot:
    id: str
    learner_name: str
    state: str
    objective_index: int
    objectives_total: int
    attempts: int
    objective: ObjectiveView | None = None
    challenge: ChallengeView | None = None
    last_submission: SubmissionView | None = None
    closing_narrative: str | None = None
    rooms: list[str] = field(default_factory=list)
