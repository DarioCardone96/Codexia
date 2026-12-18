"""State machine of a learning session.

Every legal move is listed in one table. Anything not in the table is refused,
so the game can never jump to an inconsistent state (for example, evaluating a
submission while no challenge is active).
"""

from enum import Enum


class SessionState(str, Enum):
    AWAITING_CHALLENGE = "AwaitingChallenge"
    AWAITING_SUBMISSION = "AwaitingSubmission"
    EVALUATION_IN_PROGRESS = "EvaluationInProgress"
    SHOWING_FEEDBACK = "ShowingFeedback"
    COMPLETED = "Completed"


class SessionEvent(str, Enum):
    CHALLENGE_READY = "challenge_ready"
    SUBMIT = "submit"
    EVALUATED = "evaluated"
    EVALUATION_FAILED = "evaluation_failed"  # the sandbox itself broke: the learner may resubmit
    RETRY = "retry"
    NEW_CHALLENGE = "new_challenge"
    FINISH = "finish"


class InvalidTransition(Exception):
    """The requested action is not allowed in the current state."""


_TRANSITIONS: dict[tuple[SessionState, SessionEvent], SessionState] = {
    (SessionState.AWAITING_CHALLENGE, SessionEvent.CHALLENGE_READY): SessionState.AWAITING_SUBMISSION,
    (SessionState.AWAITING_SUBMISSION, SessionEvent.SUBMIT): SessionState.EVALUATION_IN_PROGRESS,
    (SessionState.EVALUATION_IN_PROGRESS, SessionEvent.EVALUATED): SessionState.SHOWING_FEEDBACK,
    (SessionState.EVALUATION_IN_PROGRESS, SessionEvent.EVALUATION_FAILED): SessionState.AWAITING_SUBMISSION,
    (SessionState.SHOWING_FEEDBACK, SessionEvent.RETRY): SessionState.AWAITING_SUBMISSION,
    (SessionState.SHOWING_FEEDBACK, SessionEvent.NEW_CHALLENGE): SessionState.AWAITING_CHALLENGE,
    (SessionState.SHOWING_FEEDBACK, SessionEvent.FINISH): SessionState.COMPLETED,
}


def next_state(current: SessionState, event: SessionEvent) -> SessionState:
    """Return the state reached from `current` when `event` happens, or raise InvalidTransition."""
    try:
        return _TRANSITIONS[(current, event)]
    except KeyError:
        raise InvalidTransition(f"'{event.value}' is not allowed while the session is in state {current.value}") from None
