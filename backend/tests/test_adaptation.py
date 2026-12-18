from app.domain.adaptation import (
    ActionKind,
    AttemptEvidence,
    GuidedPracticeStrategy,
    ProgressiveChallengeStrategy,
    RemediationStrategy,
    select_strategy,
)


def decide(**evidence):
    data = AttemptEvidence(**evidence)
    return select_strategy(data).choose_next_action(data)


def test_strategy_selection():
    assert isinstance(select_strategy(AttemptEvidence(True, 1, 0, 1)), ProgressiveChallengeStrategy)
    assert isinstance(select_strategy(AttemptEvidence(False, 1, 0, 1)), GuidedPracticeStrategy)
    assert isinstance(select_strategy(AttemptEvidence(False, 3, 0, 2)), RemediationStrategy)


def test_first_try_without_hints_raises_difficulty():
    action = decide(passed=True, attempts=1, hints_used=0, difficulty=1)
    assert (action.kind, action.difficulty) == (ActionKind.ADVANCE, 2)


def test_difficulty_never_exceeds_the_maximum():
    assert decide(passed=True, attempts=1, hints_used=0, difficulty=3).difficulty == 3


def test_solving_with_many_hints_lowers_difficulty():
    action = decide(passed=True, attempts=2, hints_used=2, difficulty=2)
    assert (action.kind, action.difficulty) == (ActionKind.ADVANCE, 1)


def test_solving_with_a_little_help_keeps_difficulty():
    assert decide(passed=True, attempts=2, hints_used=0, difficulty=2).difficulty == 2


def test_failure_means_retry():
    action = decide(passed=False, attempts=1, hints_used=0, difficulty=2)
    assert (action.kind, action.difficulty) == (ActionKind.RETRY, 2)


def test_repeated_failures_get_an_easier_challenge():
    action = decide(passed=False, attempts=3, hints_used=1, difficulty=2)
    assert (action.kind, action.difficulty) == (ActionKind.REMEDIATE, 1)


def test_repeated_failures_at_lowest_difficulty_keep_practising():
    action = decide(passed=False, attempts=4, hints_used=2, difficulty=1)
    assert (action.kind, action.difficulty) == (ActionKind.RETRY, 1)
