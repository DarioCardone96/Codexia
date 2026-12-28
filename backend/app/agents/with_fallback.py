"""Fallback: what the orchestrator actually talks to.

Each class here implements one of the orchestrator's ports by asking an agent
first and, if the agent has nothing valid to offer, by using the curated content.
The orchestrator therefore always receives usable content and never needs to know
whether it came from the AI or from the safety net (the audit log does record it).
"""

from app.agents.challenge_designer import ChallengeDesignerAgent, DesignContext
from app.agents.evaluator import EvaluatorAgent, FeedbackContext
from app.agents.game_master import GameMasterAgent, StoryContext
from app.domain.challenge import ChallengeSpec, SandboxResult
from app.domain.curriculum import CURRICULUM, CurriculumObjective
from app.observability.interactions import AgentInteraction, InteractionLog
from app.orchestration.ports import ChallengeSource, FeedbackWriter, Storyteller


def _record_fallback(log: InteractionLog, session_id: str, role: str) -> None:
    log.record(AgentInteraction(session_id=session_id, role=role, provider="-", model="-", prompt_version="-", attempt=0, outcome="fallback"))


class AgentChallengeSource:
    def __init__(self, agent: ChallengeDesignerAgent, fallback: ChallengeSource, log: InteractionLog):
        self._agent, self._fallback, self._log = agent, fallback, log

    def get_challenge(self, objective: CurriculumObjective, difficulty: int, used_keys: set[str], session_id: str) -> ChallengeSpec:
        challenge = self._agent.run(DesignContext(objective, difficulty), session_id)
        if challenge is not None:
            return challenge
        _record_fallback(self._log, session_id, self._agent.role)
        return self._fallback.get_challenge(objective, difficulty, used_keys, session_id)


class AgentStoryteller:
    def __init__(self, agent: GameMasterAgent, fallback: Storyteller, log: InteractionLog):
        self._agent, self._fallback, self._log = agent, fallback, log

    def introduce(self, objective: CurriculumObjective, learner_name: str, session_id: str) -> str:
        context = StoryContext(objective, learner_name, floor=CURRICULUM.index(objective) + 1, floors_total=len(CURRICULUM))
        narrative = self._agent.run(context, session_id)
        if narrative is not None:
            return narrative
        _record_fallback(self._log, session_id, self._agent.role)
        return self._fallback.introduce(objective, learner_name, session_id)

    def conclude(self, learner_name: str) -> str:
        return self._fallback.conclude(learner_name)


class AgentFeedbackWriter:
    def __init__(self, agent: EvaluatorAgent, fallback: FeedbackWriter, log: InteractionLog):
        self._agent, self._fallback, self._log = agent, fallback, log

    def explain(self, challenge_title: str, challenge_prompt: str, code: str, result: SandboxResult, session_id: str, reference_solution: str = "") -> str:
        explanation = self._agent.run(FeedbackContext(challenge_title, challenge_prompt, code, result, reference_solution), session_id)
        if explanation is not None:
            return explanation
        _record_fallback(self._log, session_id, self._agent.role)
        return self._fallback.explain(challenge_title, challenge_prompt, code, result, session_id)
