"""Request and response schemas of the API (Pydantic): the contract with the frontend."""

from pydantic import BaseModel, ConfigDict, Field

MAX_CODE_LENGTH = 20_000


class StartSessionRequest(BaseModel):
    learner_name: str = Field(min_length=1, max_length=40, description="Nickname shown in the game.")


class SubmitCodeRequest(BaseModel):
    code: str = Field(min_length=1, max_length=MAX_CODE_LENGTH)


class _FromDomain(BaseModel):
    # Lets the schemas be built directly from the orchestrator's snapshot objects.
    model_config = ConfigDict(from_attributes=True)


class ObjectiveResponse(_FromDomain):
    id: str
    title: str
    room: str
    description: str


class ChallengeResponse(_FromDomain):
    id: str
    title: str
    narrative: str
    prompt: str
    starter_code: str
    difficulty: int
    source: str
    hints_total: int
    hints_revealed: list[str]


class CaseResponse(_FromDomain):
    name: str
    outcome: str
    message: str


class SubmissionResponse(_FromDomain):
    id: str
    status: str
    code: str
    passed: bool | None
    passed_count: int
    total_count: int
    cases: list[CaseResponse]
    feedback: str | None
    next_action: str | None


class SessionResponse(_FromDomain):
    id: str
    learner_name: str
    state: str
    objective_index: int
    objectives_total: int
    attempts: int
    objective: ObjectiveResponse | None
    challenge: ChallengeResponse | None
    last_submission: SubmissionResponse | None
    closing_narrative: str | None
    rooms: list[str]
