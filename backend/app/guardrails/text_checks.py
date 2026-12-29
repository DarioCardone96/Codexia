"""The links of the chain that validates text written by the Game Master and by the Evaluator."""

import json
from dataclasses import dataclass

from app.guardrails.chain import Check, build_chain
from app.guardrails.safety import text_problems


@dataclass
class TextCandidate:
    raw: str  # the text returned by the model: untrusted data
    expected_verdict: str | None = None  # for the Evaluator: what the tests really said ("passed" / "failed")
    text: str = ""  # filled in by the schema check
    declared_verdict: str | None = None
    reference_solution: str = ""  # only used by the checks, never sent to the model
    student_code: str = ""


class TextSchemaCheck(Check):
    """1. Schema: JSON with the expected text field (and, for the Evaluator, a verdict field)."""

    name = "schema"

    def __init__(self, text_field: str):
        super().__init__()
        self._text_field = text_field

    def inspect(self, candidate: TextCandidate) -> list[str]:
        try:
            data = json.loads(candidate.raw)
        except json.JSONDecodeError:
            return ["the output is not valid JSON"]
        text = data.get(self._text_field) if isinstance(data, dict) else None
        if not isinstance(text, str) or not text.strip():
            return [f"missing text field '{self._text_field}'"]
        candidate.text = text.strip()
        candidate.declared_verdict = data.get("verdict")
        return []


class VerdictConsistencyCheck(Check):
    """2. Consistency with the facts: the Evaluator must explain the outcome decided by the tests,
    not a different one. If it says "passed" when the tests failed (or the opposite), it is discarded."""

    name = "consistency"

    def inspect(self, candidate: TextCandidate) -> list[str]:
        if candidate.declared_verdict != candidate.expected_verdict:
            return [f"the explanation describes the outcome as '{candidate.declared_verdict}' but the tests say '{candidate.expected_verdict}'"]
        return []


class TextSafetyCheck(Check):
    """3. Safety: no inappropriate wording."""

    name = "safety"

    def inspect(self, candidate: TextCandidate) -> list[str]:
        return text_problems(candidate.text, "text")


class TextPedagogyCheck(Check):
    """4. Pedagogy: readable length and no ready-made solution (the learner must write it)."""

    name = "pedagogy"

    def __init__(self, min_length: int, max_length: int):
        super().__init__()
        self._min_length = min_length
        self._max_length = max_length

    def inspect(self, candidate: TextCandidate) -> list[str]:
        problems = []
        if not self._min_length <= len(candidate.text) <= self._max_length:
            problems.append(f"the text must be between {self._min_length} and {self._max_length} characters (it is {len(candidate.text)})")
        # Quoting a single line (for example to point at a missing colon) is fine; a whole function is not.
        if "```" in candidate.text or ("def " in candidate.text and "return" in candidate.text):
            problems.append("the text must not contain code blocks or complete functions")
        return problems


# Shorter lines ("else:", "return x") are too common to count as giving the solution away.
MIN_SOLUTION_LINE = 10


def _without_spaces(code: str) -> str:
    return "".join(code.split())


class SolutionLineCheck(Check):
    """5. No single line of the reference solution, unless the learner already wrote it."""

    name = "solution_line"

    def inspect(self, candidate: TextCandidate) -> list[str]:
        text = _without_spaces(candidate.text)
        written = {_without_spaces(line) for line in candidate.student_code.splitlines()}
        for line in candidate.reference_solution.splitlines():
            line = line.strip()
            if len(line) < MIN_SOLUTION_LINE or line.startswith(("def ", "#")):
                continue
            compact = _without_spaces(line)
            if compact in text and compact not in written:
                return ["the text must not contain a line of the solution: explain it in words"]
        return []


def narrative_chain() -> Check:
    return build_chain(TextSchemaCheck("narrative"), TextSafetyCheck(), TextPedagogyCheck(min_length=80, max_length=700))


def feedback_chain() -> Check:
    return build_chain(
        TextSchemaCheck("explanation"),
        VerdictConsistencyCheck(),
        TextSafetyCheck(),
        TextPedagogyCheck(min_length=40, max_length=800),
        SolutionLineCheck(),
    )
