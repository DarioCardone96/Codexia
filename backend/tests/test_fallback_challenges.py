"""Objective check of the curated exercises: each reference solution must pass its own tests,
and the starter code (an empty function) must not."""

import subprocess
import sys

import pytest

from app.domain.curriculum import CURRICULUM, MAX_DIFFICULTY, MIN_DIFFICULTY
from app.domain.fallback_challenges import FALLBACK_CHALLENGES


def run_tests(folder, solution: str, tests: str) -> bool:
    (folder / "solution.py").write_text(solution, encoding="utf-8")
    (folder / "test_solution.py").write_text(tests, encoding="utf-8")
    process = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "test_solution.py"],
        cwd=folder,
        capture_output=True,
    )
    return process.returncode == 0


def test_every_topic_has_every_difficulty():
    available = {(challenge.objective_id, challenge.difficulty) for challenge in FALLBACK_CHALLENGES}
    expected = {(objective.id, level) for objective in CURRICULUM for level in range(MIN_DIFFICULTY, MAX_DIFFICULTY + 1)}
    assert available == expected


def test_keys_are_unique():
    keys = [challenge.key for challenge in FALLBACK_CHALLENGES]
    assert len(keys) == len(set(keys))


@pytest.mark.parametrize("challenge", FALLBACK_CHALLENGES, ids=lambda challenge: challenge.key)
def test_reference_solution_passes_and_starter_code_fails(challenge, tmp_path):
    good = tmp_path / "good"
    good.mkdir()
    assert run_tests(good, challenge.reference_solution, challenge.tests)

    empty = tmp_path / "empty"
    empty.mkdir()
    assert not run_tests(empty, challenge.starter_code, challenge.tests)

    assert len(challenge.hints) >= 1
