"""Challenge Designer agent: proposes an exercise with its tests and a reference solution."""

import random
from dataclasses import dataclass

from app.agents.base import Agent
from app.domain.challenge import ChallengeSpec
from app.domain.challenge_factory import creator_for
from app.domain.curriculum import CurriculumObjective
from app.guardrails.chain import Verdict
from app.guardrails.challenge_checks import ChallengeCandidate, ChallengeProposal, challenge_chain
from app.orchestration.ports import SandboxRunner

DIFFICULTY_GUIDE = {
    1: "Level 1 (easy): one single idea, solvable in 1-3 lines.",
    2: "Level 2 (medium): combines two ideas or needs a few steps (4-8 lines).",
    3: "Level 3 (hard): needs care for special cases (empty input, zero, limits), 6-12 lines.",
}

EXAMPLE = """{
  "title": "Il doppio dell'eco",
  "prompt": "Scrivi la funzione `raddoppia(numero)` che restituisce il doppio del numero ricevuto. Esempio: `raddoppia(4)` restituisce `8`.",
  "function_name": "raddoppia",
  "starter_code": "def raddoppia(numero):\\n    # scrivi qui il tuo codice\\n    pass\\n",
  "reference_solution": "def raddoppia(numero):\\n    return numero * 2\\n",
  "tests": "from solution import raddoppia\\n\\n\\ndef test_positivo():\\n    assert raddoppia(4) == 8\\n\\n\\ndef test_zero():\\n    assert raddoppia(0) == 0\\n\\n\\ndef test_negativo():\\n    assert raddoppia(-3) == -6\\n",
  "hints": ["Il doppio di un numero si ottiene moltiplicandolo per 2.", "Ricordati di restituire il risultato con return."]
}"""


# A different idea each time pushes the model away from always writing the same exercise.
THEMES = [
    "monete e tesori", "pozioni e ingredienti", "passi e distanze", "età e anni", "temperature", "punteggi di una gara",
    "parole e lettere", "giorni e ore", "prezzi al mercato", "draghi e cavalieri", "libri e pagine", "stelle e pianeti",
]


@dataclass(frozen=True)
class DesignContext:
    objective: CurriculumObjective
    difficulty: int


class ChallengeDesignerAgent(Agent[DesignContext, ChallengeSpec]):
    role = "challenge_designer"
    temperature = 0.8

    def __init__(self, llm, log, sandbox: SandboxRunner):
        super().__init__(llm, log)
        self._chain = challenge_chain(sandbox)

    def instructions(self) -> str:
        return (
            "You design small Python exercises for beginners. All text for the learner (title, prompt, hints) is in "
            "Italian; function and parameter names are Italian words in snake_case without accents.\n"
            "Rules:\n"
            "- The learner writes ONE function. The prompt names it between backticks with its parameters, says exactly "
            "what it returns and gives one example.\n"
            "- starter_code: only the function signature, a comment and `pass`.\n"
            "- reference_solution: a correct, simple solution, using only what a beginner knows.\n"
            "- tests: pytest code that starts with `from solution import <function_name>` and has 3 to 5 functions "
            "named test_..., each with plain `assert` statements. Tests are deterministic, need no other import and "
            "must be consistent with the prompt and with the reference solution.\n"
            "- hints: 2 suggestions in words, from general to specific, without code to copy.\n"
            "- No input(), no print-based checks, no files, no network, no randomness.\n"
            "Double-check every expected value in the tests by computing it with the reference solution."
        )

    def prompt(self, context: DesignContext) -> str:
        objective = context.objective
        return (
            f"Topic: {objective.title}. {objective.description}\n"
            f"Requirement for this topic: {creator_for(objective.id).guidance}\n"
            f"{DIFFICULTY_GUIDE[context.difficulty]}\n"
            f"Setting: the fantasy room \"{objective.room}\" (use it only to give the title some flavour).\n"
            f"Idea to build the exercise on: {random.choice(THEMES)}.\n"
            "The example below shows ONLY the JSON format. Do NOT reuse its title, its function `raddoppia` or its "
            "task: invent a different exercise about the topic and the idea given above.\n"
            f"{EXAMPLE}"
        )

    def answer_schema(self) -> dict:
        return ChallengeProposal.model_json_schema()

    def facts(self, context: DesignContext) -> dict:
        return {"objective_id": context.objective.id, "difficulty": context.difficulty}

    def validate(self, raw_answer: str, context: DesignContext) -> tuple[Verdict, ChallengeSpec | None]:
        candidate = ChallengeCandidate(raw=raw_answer, objective=context.objective, difficulty=context.difficulty)
        verdict = self._chain.handle(candidate)
        return verdict, candidate.spec if verdict.accepted else None
