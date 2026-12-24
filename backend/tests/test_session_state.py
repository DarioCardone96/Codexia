import pytest

from app.domain.session_state import InvalidTransition, SessionEvent, SessionState, next_state


def test_happy_path_of_a_turn():
    state = SessionState.AWAITING_CHALLENGE
    state = next_state(state, SessionEvent.CHALLENGE_READY)
    assert state is SessionState.AWAITING_SUBMISSION
    state = next_state(state, SessionEvent.SUBMIT)
    assert state is SessionState.EVALUATION_IN_PROGRESS
    state = next_state(state, SessionEvent.EVALUATED)
    assert state is SessionState.SHOWING_FEEDBACK
    assert next_state(state, SessionEvent.FINISH) is SessionState.COMPLETED


def test_sandbox_failure_lets_the_learner_submit_again():
    assert next_state(SessionState.EVALUATION_IN_PROGRESS, SessionEvent.EVALUATION_FAILED) is SessionState.AWAITING_SUBMISSION


@pytest.mark.parametrize(
    ("state", "event"),
    [
        (SessionState.AWAITING_CHALLENGE, SessionEvent.SUBMIT),
        (SessionState.EVALUATION_IN_PROGRESS, SessionEvent.SUBMIT),
        (SessionState.AWAITING_SUBMISSION, SessionEvent.FINISH),
        (SessionState.COMPLETED, SessionEvent.SUBMIT),
        (SessionState.COMPLETED, SessionEvent.NEW_CHALLENGE),
    ],
)
def test_illegal_moves_are_refused(state, event):
    with pytest.raises(InvalidTransition):
        next_state(state, event)
