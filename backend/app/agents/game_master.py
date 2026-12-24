"""Game Master agent: tells the piece of story that introduces a floor of the Tower."""

import re
from dataclasses import dataclass

from app.agents.base import Agent
from app.domain.curriculum import CurriculumObjective
from app.guardrails.chain import Verdict
from app.guardrails.text_checks import TextCandidate, narrative_chain


@dataclass(frozen=True)
class StoryContext:
    objective: CurriculumObjective
    learner_name: str
    floor: int
    floors_total: int


def safe_name(name: str) -> str:
    """Keep only letters, digits and spaces of the nickname before putting it in a prompt."""
    return re.sub(r"[^\w ]", "", name)[:40].strip() or "Viaggiatore"


class GameMasterAgent(Agent[StoryContext, str]):
    role = "game_master"
    temperature = 0.9

    def __init__(self, llm, log):
        super().__init__(llm, log)
        self._chain = narrative_chain()

    def instructions(self) -> str:
        return (
            "You are the Game Master of 'La Torre degli Algoritmi', a fantasy tower where each floor teaches one "
            "programming topic. You write short, vivid narration in Italian, addressed to the player with 'tu'. "
            "You never write code and you never state or solve the exercise: you only set the scene."
        )

    def prompt(self, context: StoryContext) -> str:
        return (
            f"The player <learner_data>{safe_name(context.learner_name)}</learner_data> enters floor "
            f"{context.floor} of {context.floors_total}: \"{context.objective.room}\".\n"
            f"Topic of this floor: {context.objective.title} ({context.objective.description})\n"
            "Write 2 or 3 sentences in Italian (at most 500 characters) describing the room and the obstacle, "
            "with a metaphor that recalls the topic. Do not mention code or tests explicitly.\n"
            'Answer with JSON: {"narrative": "..."}'
        )

    def answer_schema(self) -> dict:
        return {"type": "object", "properties": {"narrative": {"type": "string"}}, "required": ["narrative"]}

    def facts(self, context: StoryContext) -> dict:
        return {"objective_id": context.objective.id}

    def validate(self, raw_answer: str, context: StoryContext) -> tuple[Verdict, str | None]:
        candidate = TextCandidate(raw=raw_answer)
        verdict = self._chain.handle(candidate)
        return verdict, candidate.text if verdict.accepted else None
