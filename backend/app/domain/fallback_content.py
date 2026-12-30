"""Deterministic content: curated challenges, curated story and template feedback.

These classes need no AI. They make the game playable on their own and they are
the fallback used when an agent fails or produces invalid output.
"""

from app.domain.challenge import ChallengeSpec, SandboxResult
from app.domain.curriculum import CurriculumObjective
from app.domain.fallback_challenges import FALLBACK_CHALLENGES


class FallbackChallengeSource:
    def __init__(self, challenges: tuple[ChallengeSpec, ...] = FALLBACK_CHALLENGES):
        self._challenges = challenges

    def get_challenge(self, objective: CurriculumObjective, difficulty: int, used_keys: set[str], session_id: str = "") -> ChallengeSpec:
        """Return the curated challenge of this topic whose difficulty is closest to the requested one.

        Challenges the learner has already seen are avoided when an alternative exists.
        """
        on_topic = [challenge for challenge in self._challenges if challenge.objective_id == objective.id]
        if not on_topic:
            raise LookupError(f"no curated challenge for objective '{objective.id}'")
        fresh = [challenge for challenge in on_topic if challenge.key not in used_keys]
        candidates = fresh or on_topic
        return min(candidates, key=lambda challenge: abs(challenge.difficulty - difficulty))


class CuratedStoryteller:
    def introduce(self, objective: CurriculumObjective, learner_name: str, session_id: str = "") -> str:
        return f"{objective.room}. {objective.story}"

    def conclude(self, learner_name: str) -> str:
        return (
            f"L'ultima porta si apre e la luce inonda la sommità della Torre. {learner_name}, hai attraversato "
            "ogni piano: variabili, condizioni, cicli, funzioni e liste non hanno più segreti per te."
        )


class TemplateFeedbackWriter:
    def explain(self, challenge_title: str, challenge_prompt: str, code: str, result: SandboxResult, session_id: str = "", reference_solution: str = "") -> str:
        if result.status == "timeout":
            return (
                "Il tuo codice non ha terminato entro il tempo limite. "
                "Controlla che non ci sia un ciclo che non si ferma mai."
            )
        if result.status != "completed" or result.total == 0:
            return (
                "Non è stato possibile eseguire i test. Di solito succede per un errore di sintassi "
                "oppure perché la funzione richiesta non esiste con il nome indicato nella consegna."
            )
        if result.all_passed:
            return f"Ottimo lavoro! Il tuo codice supera tutti i {result.total} test."

        first_failed = next(case for case in result.cases if case.outcome == "failed")
        detail = f" Dettaglio: {first_failed.message}" if first_failed.message else ""
        return (
            f"Il tuo codice supera {result.passed} test su {result.total}. "
            f"Il primo test non superato è `{first_failed.name}`.{detail} "
            "Rileggi la consegna e riprova: puoi anche chiedere un indizio."
        )
