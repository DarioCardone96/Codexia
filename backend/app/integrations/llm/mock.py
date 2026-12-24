"""Fake LLM provider: no model involved, the same request always gets the same answer.

It lets the whole pipeline (agents, guardrails, sandbox verification) run in
tests and demos without a GPU. Its answers are built from the curated content.
"""

import json
import re

from app.agents.llm import LlmRequest, LlmResponse
from app.domain.curriculum import objective_by_id
from app.domain.fallback_challenges import FALLBACK_CHALLENGES


class MockLlmProvider:
    name = "mock"
    model = "mock-1"

    def generate(self, request: LlmRequest) -> LlmResponse:
        answer = getattr(self, f"_{request.role}")(request.facts)
        return LlmResponse(text=json.dumps(answer, ensure_ascii=False), provider=self.name, model=self.model)

    def _game_master(self, facts: dict) -> dict:
        objective = objective_by_id(facts["objective_id"])
        return {"narrative": f"{objective.room}. {objective.story}"}

    def _challenge_designer(self, facts: dict) -> dict:
        challenge = next(
            item for item in FALLBACK_CHALLENGES
            if item.objective_id == facts["objective_id"] and item.difficulty == facts["difficulty"]
        )
        function_name = re.search(r"from solution import (\w+)", challenge.tests).group(1)
        return {
            "title": challenge.title,
            "prompt": challenge.prompt,
            "function_name": function_name,
            "starter_code": challenge.starter_code,
            "reference_solution": challenge.reference_solution,
            "tests": challenge.tests,
            "hints": list(challenge.hints),
        }

    def _evaluator(self, facts: dict) -> dict:
        if facts["verdict"] == "passed":
            explanation = f"Ottimo lavoro: il tuo codice supera tutti i {facts['total']} test. Hai applicato bene l'argomento di questo piano."
        else:
            explanation = (
                f"Il tuo codice supera {facts['passed']} test su {facts['total']}. Guarda il primo test non superato "
                "e confronta il valore atteso con quello che restituisce la tua funzione."
            )
        return {"verdict": facts["verdict"], "explanation": explanation}
