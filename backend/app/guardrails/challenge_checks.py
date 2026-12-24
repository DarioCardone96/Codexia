"""The links of the chain that validates an exercise proposed by the Challenge Designer."""

import ast
import json
import uuid
from dataclasses import dataclass

from pydantic import BaseModel, Field, ValidationError

from app.domain.challenge import ChallengeSpec
from app.domain.challenge_factory import creator_for
from app.domain.curriculum import CurriculumObjective
from app.guardrails.chain import Check, build_chain
from app.guardrails.safety import code_problems, text_problems
from app.orchestration.ports import SandboxError, SandboxRunner

MIN_TESTS = 2


class ChallengeProposal(BaseModel):
    """The JSON shape the Challenge Designer must produce."""

    title: str = Field(min_length=3, max_length=120)
    prompt: str = Field(min_length=20, max_length=900)
    function_name: str = Field(pattern=r"^[a-z_][a-z0-9_]{1,40}$")
    starter_code: str = Field(min_length=5, max_length=2000)
    reference_solution: str = Field(min_length=5, max_length=3000)
    tests: str = Field(min_length=20, max_length=4000)
    hints: list[str] = Field(min_length=1, max_length=3)


@dataclass
class ChallengeCandidate:
    raw: str  # the text returned by the model: untrusted data
    objective: CurriculumObjective
    difficulty: int
    function_name: str = ""
    spec: ChallengeSpec | None = None  # filled in by the schema check


def _defined_functions(code: str) -> set[str]:
    return {node.name for node in ast.walk(ast.parse(code)) if isinstance(node, ast.FunctionDef)}


class ChallengeSchemaCheck(Check):
    """1. Schema: the output is JSON with exactly the expected fields and sizes."""

    name = "schema"

    def inspect(self, candidate: ChallengeCandidate) -> list[str]:
        try:
            proposal = ChallengeProposal.model_validate(json.loads(candidate.raw))
        except json.JSONDecodeError:
            return ["the output is not valid JSON"]
        except ValidationError as error:
            return [f"{'.'.join(str(part) for part in issue['loc'])}: {issue['msg']}" for issue in error.errors()]

        candidate.function_name = proposal.function_name
        candidate.spec = creator_for(candidate.objective.id).build(
            key=f"generated-{uuid.uuid4().hex[:10]}",
            difficulty=candidate.difficulty,
            title=proposal.title,
            prompt=proposal.prompt,
            starter_code=proposal.starter_code,
            tests=proposal.tests,
            reference_solution=proposal.reference_solution,
            hints=proposal.hints,
            source="generated",
        )
        return []


class ChallengeSafetyCheck(Check):
    """3. Safety: no dangerous code, no inappropriate text."""

    name = "safety"

    def inspect(self, candidate: ChallengeCandidate) -> list[str]:
        spec = candidate.spec
        problems = (
            code_problems(spec.reference_solution, "reference_solution")
            + code_problems(spec.tests, "tests")
            + code_problems(spec.starter_code, "starter_code")
        )
        for label, text in (("title", spec.title), ("prompt", spec.prompt), ("hints", " ".join(spec.hints))):
            problems += text_problems(text, label)
        return problems


class ChallengeCurriculumCheck(Check):
    """2. Curriculum: the exercise is well formed and really practises the topic of this floor."""

    name = "curriculum"

    def inspect(self, candidate: ChallengeCandidate) -> list[str]:
        spec, function = candidate.spec, candidate.function_name
        problems = []

        # Everything below reads the code as a syntax tree, so it must be valid Python first.
        for label, code in (("reference_solution", spec.reference_solution), ("tests", spec.tests), ("starter_code", spec.starter_code)):
            try:
                ast.parse(code)
            except SyntaxError as error:
                problems.append(f"{label}: not valid Python ({error.msg}, line {error.lineno})")
        if problems:
            return problems

        tests_tree = ast.parse(spec.tests)
        imported = {
            alias.name
            for node in ast.walk(tests_tree)
            if isinstance(node, ast.ImportFrom) and node.module == "solution"
            for alias in node.names
        }
        if function not in imported:
            problems.append(f"tests must contain 'from solution import {function}'")
        if function not in _defined_functions(spec.reference_solution):
            problems.append(f"reference_solution must define the function '{function}'")
        if function not in _defined_functions(spec.starter_code):
            problems.append(f"starter_code must define the function '{function}'")

        test_functions = [node for node in tests_tree.body if isinstance(node, ast.FunctionDef) and node.name.startswith("test_")]
        if len(test_functions) < MIN_TESTS:
            problems.append(f"tests must contain at least {MIN_TESTS} functions named test_...")
        for test in test_functions:
            if not any(isinstance(node, ast.Assert) for node in ast.walk(test)):
                problems.append(f"test '{test.name}' has no assert")

        return problems + spec.topic_violations()


# Function name used by the example shown in the Challenge Designer prompt: a proposal that reuses it is a copy.
EXAMPLE_FUNCTION_NAME = "raddoppia"


class ChallengePedagogyCheck(Check):
    """4. Pedagogy: the text helps the learner and does not give the answer away."""

    name = "pedagogy"

    def inspect(self, candidate: ChallengeCandidate) -> list[str]:
        spec, function = candidate.spec, candidate.function_name
        problems = []
        if function == EXAMPLE_FUNCTION_NAME:
            problems.append("the exercise is a copy of the example: invent a different one, with another function name")
        if function not in spec.prompt:
            problems.append(f"the prompt must name the function '{function}' the learner has to write")
        if spec.starter_code.strip() == spec.reference_solution.strip():
            problems.append("starter_code must not already contain the solution")

        solution_lines = [
            line.strip() for line in spec.reference_solution.splitlines()
            if len(line.strip()) >= 20 and not line.strip().startswith("def ")
        ]
        visible_text = spec.prompt + "\n" + "\n".join(spec.hints)
        if any(line in visible_text for line in solution_lines):
            problems.append("prompt and hints must not contain lines of the reference solution")
        if any("def " in hint for hint in spec.hints):
            problems.append("hints must be suggestions in words, not code to copy")
        return problems


class ChallengeVerificationCheck(Check):
    """5. Objective verification: the reference solution must pass the generated tests in the sandbox,
    and the empty starter code must not (otherwise the tests check nothing)."""

    name = "verification"

    def __init__(self, sandbox: SandboxRunner):
        super().__init__()
        self._sandbox = sandbox

    def inspect(self, candidate: ChallengeCandidate) -> list[str]:
        spec = candidate.spec
        try:
            reference = self._sandbox.run(spec.reference_solution, spec.tests)
            if not reference.all_passed:
                failed = next((case for case in reference.cases if case.outcome == "failed"), None)
                detail = f" (first failing test: {failed.name}: {failed.message[:200]})" if failed else f" (status: {reference.status})"
                return ["the reference solution does not pass the generated tests" + detail]
            if self._sandbox.run(spec.starter_code, spec.tests).all_passed:
                return ["the tests pass even with the empty starter code: they do not check the solution"]
        except SandboxError as error:
            return [f"the exercise could not be verified: {error}"]
        return []


def challenge_chain(sandbox: SandboxRunner) -> Check:
    return build_chain(
        ChallengeSchemaCheck(),
        ChallengeCurriculumCheck(),
        ChallengeSafetyCheck(),
        ChallengePedagogyCheck(),
        ChallengeVerificationCheck(sandbox),
    )
