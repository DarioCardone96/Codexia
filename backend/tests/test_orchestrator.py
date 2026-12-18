import pytest

from app.domain.session_state import InvalidTransition
from app.orchestration.ports import SandboxError
from tests.conftest import FAILED, PASSED


def play(orchestrator, session_id, key):
    """Submit some code and run its evaluation, as the API does."""
    submission_id, created = orchestrator.submit(session_id, "print('code')", key)
    if created:
        orchestrator.evaluate(submission_id)
    return submission_id


def test_new_session_starts_with_a_challenge_on_the_first_topic(orchestrator):
    snapshot = orchestrator.get_snapshot(orchestrator.start_session("Ada"))

    assert snapshot.state == "AwaitingSubmission"
    assert snapshot.objective.id == "variables"
    assert snapshot.challenge.difficulty == 1
    assert snapshot.challenge.narrative


def test_the_sandbox_receives_the_learner_code_and_the_challenge_tests(orchestrator, sandbox):
    sandbox.will_return(PASSED)
    session_id = orchestrator.start_session("Ada")
    play(orchestrator, session_id, "key-0001")

    solution, tests = sandbox.runs[0]
    assert solution == "print('code')"
    assert "from solution import" in tests


def test_passing_then_continuing_moves_to_the_next_topic_and_raises_difficulty(orchestrator, sandbox):
    sandbox.will_return(PASSED)
    session_id = orchestrator.start_session("Ada")
    play(orchestrator, session_id, "key-0001")

    feedback = orchestrator.get_snapshot(session_id)
    assert feedback.state == "ShowingFeedback"
    assert feedback.last_submission.passed is True
    assert feedback.last_submission.next_action == "advance"

    orchestrator.continue_session(session_id)
    snapshot = orchestrator.get_snapshot(session_id)
    assert snapshot.state == "AwaitingSubmission"
    assert snapshot.objective.id == "conditionals"
    assert snapshot.challenge.difficulty == 2
    assert snapshot.attempts == 0


def test_failing_means_retrying_the_same_challenge(orchestrator, sandbox):
    sandbox.will_return(FAILED)
    session_id = orchestrator.start_session("Ada")
    first_challenge = orchestrator.get_snapshot(session_id).challenge.id
    play(orchestrator, session_id, "key-0001")

    feedback = orchestrator.get_snapshot(session_id)
    assert feedback.last_submission.passed is False
    assert "test_b" in feedback.last_submission.feedback

    orchestrator.continue_session(session_id)
    snapshot = orchestrator.get_snapshot(session_id)
    assert snapshot.state == "AwaitingSubmission"
    assert snapshot.challenge.id == first_challenge
    assert snapshot.attempts == 1


def test_three_failures_bring_an_easier_challenge_on_the_same_topic(orchestrator, sandbox):
    sandbox.will_return(PASSED, FAILED, FAILED, FAILED)
    session_id = orchestrator.start_session("Ada")
    play(orchestrator, session_id, "key-0001")
    orchestrator.continue_session(session_id)  # now on "conditionals" at difficulty 2

    for attempt in range(3):
        play(orchestrator, session_id, f"key-fail-{attempt}")
        orchestrator.continue_session(session_id)

    snapshot = orchestrator.get_snapshot(session_id)
    assert snapshot.objective.id == "conditionals"
    assert snapshot.challenge.difficulty == 1
    assert snapshot.state == "AwaitingSubmission"


def test_same_idempotency_key_does_not_create_a_second_submission(orchestrator, sandbox):
    sandbox.will_return(PASSED)
    session_id = orchestrator.start_session("Ada")

    first_id, first_created = orchestrator.submit(session_id, "code", "same-key-1")
    second_id, second_created = orchestrator.submit(session_id, "code", "same-key-1")
    assert (first_created, second_created) == (True, False)
    assert first_id == second_id

    orchestrator.evaluate(first_id)
    orchestrator.evaluate(first_id)  # a repeated evaluation is ignored too
    assert len(sandbox.runs) == 1
    assert orchestrator.get_snapshot(session_id).attempts == 1


def test_submitting_twice_with_different_keys_is_refused_while_evaluating(orchestrator):
    session_id = orchestrator.start_session("Ada")
    orchestrator.submit(session_id, "code", "key-0001")
    with pytest.raises(InvalidTransition):
        orchestrator.submit(session_id, "code", "key-0002")


def test_sandbox_breakdown_does_not_block_the_session(orchestrator, sandbox):
    sandbox.will_return(SandboxError("docker is down"), PASSED)
    session_id = orchestrator.start_session("Ada")
    play(orchestrator, session_id, "key-0001")

    snapshot = orchestrator.get_snapshot(session_id)
    assert snapshot.state == "AwaitingSubmission"
    assert snapshot.last_submission.status == "failed"
    assert snapshot.attempts == 0  # a technical failure is not counted as an attempt

    play(orchestrator, session_id, "key-0002")
    assert orchestrator.get_snapshot(session_id).state == "ShowingFeedback"


def test_interrupted_work_is_released_at_startup(orchestrator):
    session_id = orchestrator.start_session("Ada")
    orchestrator.submit(session_id, "code", "key-0001")  # queued, never evaluated (simulated crash)

    waiting_id = orchestrator.start_session("Bob", prepare_now=False)  # challenge never prepared (simulated crash)

    assert orchestrator.recover_interrupted_work() == 2
    assert orchestrator.get_snapshot(session_id).state == "AwaitingSubmission"
    assert orchestrator.get_snapshot(waiting_id).state == "AwaitingSubmission"


def test_hints_are_revealed_one_at_a_time_and_only_while_solving(orchestrator, sandbox):
    sandbox.will_return(PASSED)
    session_id = orchestrator.start_session("Ada")
    total = orchestrator.get_snapshot(session_id).challenge.hints_total

    for _ in range(total + 2):  # asking more than available changes nothing
        orchestrator.request_hint(session_id)
    assert len(orchestrator.get_snapshot(session_id).challenge.hints_revealed) == total

    play(orchestrator, session_id, "key-0001")
    with pytest.raises(InvalidTransition):
        orchestrator.request_hint(session_id)


def test_solving_every_topic_completes_the_game(orchestrator, sandbox):
    session_id = orchestrator.start_session("Ada")
    total = orchestrator.get_snapshot(session_id).objectives_total
    sandbox.will_return(*[PASSED] * total)

    for turn in range(total):
        play(orchestrator, session_id, f"key-turn-{turn}")
        orchestrator.continue_session(session_id)

    snapshot = orchestrator.get_snapshot(session_id)
    assert snapshot.state == "Completed"
    assert snapshot.objective_index == total
    assert "Ada" in snapshot.closing_narrative
    with pytest.raises(InvalidTransition):
        orchestrator.continue_session(session_id)
