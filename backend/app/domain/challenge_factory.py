"""Factory Method: one creator per curriculum topic.

`ChallengeCreator.build()` contains the steps common to every challenge (cleaning
the texts, keeping the difficulty in range). The actual object is produced by the
factory method `create_challenge()`, which each concrete creator overrides to
return the challenge class of its own topic.

Curated (fallback) exercises and AI-generated ones are both built through these
creators, so they come out with the same shape and the same topic rules.
Each creator also carries the guidance given to whoever writes an exercise on its topic.
"""

from abc import ABC, abstractmethod

from app.domain.challenge import (
    ChallengeSpec,
    ConditionalChallenge,
    FunctionChallenge,
    ListChallenge,
    LoopChallenge,
    VariablesChallenge,
)
from app.domain.curriculum import MAX_DIFFICULTY, MIN_DIFFICULTY


class ChallengeCreator(ABC):
    objective_id: str
    guidance: str  # what an exercise on this topic must make the learner practise

    @abstractmethod
    def create_challenge(self, **fields) -> ChallengeSpec:
        """Factory method: return the challenge class of this topic."""

    def build(
        self,
        *,
        key: str,
        difficulty: int,
        title: str,
        prompt: str,
        starter_code: str,
        tests: str,
        reference_solution: str,
        hints: list[str] | tuple[str, ...],
        source: str,
    ) -> ChallengeSpec:
        return self.create_challenge(
            key=key,
            objective_id=self.objective_id,
            difficulty=max(MIN_DIFFICULTY, min(MAX_DIFFICULTY, difficulty)),
            title=title.strip(),
            prompt=prompt.strip(),
            starter_code=_as_source_file(starter_code),
            tests=_as_source_file(tests),
            reference_solution=_as_source_file(reference_solution),
            hints=tuple(hint.strip() for hint in hints if hint.strip()),
            source=source,
        )


def _as_source_file(code: str) -> str:
    return code.strip("\n") + "\n"


class VariablesChallengeCreator(ChallengeCreator):
    objective_id = "variables"
    guidance = "The solution computes a value with arithmetic operators (+ - * / // % **) and returns it. No if, no loops."

    def create_challenge(self, **fields) -> ChallengeSpec:
        return VariablesChallenge(**fields)


class ConditionalChallengeCreator(ChallengeCreator):
    objective_id = "conditionals"
    guidance = (
        "The reference_solution MUST contain an `if` statement (with elif / else when needed) and comparison operators. "
        "Do not return a boolean expression directly: write the if explicitly. No loops."
    )

    def create_challenge(self, **fields) -> ChallengeSpec:
        return ConditionalChallenge(**fields)


class LoopChallengeCreator(ChallengeCreator):
    objective_id = "loops"
    guidance = (
        "The reference_solution MUST contain a `for` or a `while` statement that accumulates a result (a sum, a count, a text). "
        "Do not use sum(), comprehensions, recursion or formulas instead of the loop."
    )

    def create_challenge(self, **fields) -> ChallengeSpec:
        return LoopChallenge(**fields)


class FunctionChallengeCreator(ChallengeCreator):
    objective_id = "functions"
    guidance = "The exercise is about defining a function well: parameters, default values, return value, or calling another function."

    def create_challenge(self, **fields) -> ChallengeSpec:
        return FunctionChallenge(**fields)


class ListChallengeCreator(ChallengeCreator):
    objective_id = "lists"
    guidance = "The function receives a list. The reference_solution MUST scan it with a for loop, index it or build a new list."

    def create_challenge(self, **fields) -> ChallengeSpec:
        return ListChallenge(**fields)


_CREATORS: dict[str, ChallengeCreator] = {
    creator.objective_id: creator
    for creator in (
        VariablesChallengeCreator(),
        ConditionalChallengeCreator(),
        LoopChallengeCreator(),
        FunctionChallengeCreator(),
        ListChallengeCreator(),
    )
}


def creator_for(objective_id: str) -> ChallengeCreator:
    return _CREATORS[objective_id]
