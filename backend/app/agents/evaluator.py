"""Evaluator agent: explains to the learner the outcome that the tests have already decided.

It never decides whether the code is correct. It receives the verdict of the
sandbox as a fact and must repeat it in its answer: if it states a different
outcome, the consistency guardrail discards the explanation.
The model is not given the reference solution: only the guardrails read it,
to discard explanations that reveal one of its lines.
"""

from dataclasses import dataclass

from app.agents.base import Agent
from app.domain.challenge import SandboxResult
from app.guardrails.chain import Verdict
from app.guardrails.text_checks import TextCandidate, feedback_chain

MAX_CODE_CHARS = 3000


@dataclass(frozen=True)
class FeedbackContext:
    challenge_title: str
    challenge_prompt: str
    code: str
    result: SandboxResult
    reference_solution: str = ""  # for the guardrails only: it must never appear in the prompt


def verdict_of(result: SandboxResult) -> str:
    return "passed" if result.all_passed else "failed"


def describe_result(result: SandboxResult) -> str:
    if result.status == "timeout":
        return "The code did not finish within the time limit (probably an endless loop). No test passed."
    if result.status != "completed" or result.total == 0:
        return "The tests could not run at all (syntax error, or the required function is missing or misnamed)."
    lines = [f"{result.passed} of {result.total} tests passed."]
    for case in result.cases:
        detail = f" -> {case.message[:300]}" if case.message else ""
        lines.append(f"- {case.name}: {case.outcome}{detail}")
    return "\n".join(lines)


class EvaluatorAgent(Agent[FeedbackContext, str]):
    role = "evaluator"
    temperature = 0.4

    def __init__(self, llm, log):
        super().__init__(llm, log)
        self._chain = feedback_chain()

    def instructions(self) -> str:
        return (
            "You are a patient programming tutor. Automatic tests have already judged the student's code: their "
            "outcome is a fact you must not question or change. Your job is only to explain it in Italian, "
            "addressing the student with 'tu', in 2 to 4 sentences.\n"
            "If the outcome is 'failed': say what goes wrong and why, and point to what to look at, WITHOUT writing "
            "the corrected code. If it is 'passed': say what the student did well and add one short tip.\n"
            "Never write code blocks or whole functions; you may quote a few words of the student's code."
        )

    def prompt(self, context: FeedbackContext) -> str:
        return (
            f"Exercise \"{context.challenge_title}\": {context.challenge_prompt}\n\n"
            f"Outcome decided by the tests: {verdict_of(context.result)}\n"
            f"{describe_result(context.result)}\n\n"
            f"Student's code:\n<learner_data>\n{context.code[:MAX_CODE_CHARS]}\n</learner_data>\n\n"
            'Answer with JSON: {"verdict": "passed" or "failed" (copy the outcome above), "explanation": "..."}'
        )

    def answer_schema(self) -> dict:
        return {
            "type": "object",
            "properties": {"verdict": {"type": "string", "enum": ["passed", "failed"]}, "explanation": {"type": "string"}},
            "required": ["verdict", "explanation"],
        }

    def facts(self, context: FeedbackContext) -> dict:
        return {"verdict": verdict_of(context.result), "passed": context.result.passed, "total": context.result.total}

    def validate(self, raw_answer: str, context: FeedbackContext) -> tuple[Verdict, str | None]:
        candidate = TextCandidate(
            raw=raw_answer,
            expected_verdict=verdict_of(context.result),
            reference_solution=context.reference_solution,
            student_code=context.code,
        )
        verdict = self._chain.handle(candidate)
        return verdict, candidate.text if verdict.accepted else None
