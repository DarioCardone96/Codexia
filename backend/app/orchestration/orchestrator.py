"""The game orchestrator.

It is the only component that changes the game state. Everything else (curated
content, AI agents, the sandbox) only produces proposals or results, which the
orchestrator checks and records. The collaborators never talk to each other:
they are all reached through the orchestrator (Mediator role).

Rule followed by every method: the state is saved BEFORE and AFTER each slow or
external call (content generation, code execution), and no database transaction
stays open while such a call is running.
"""

from collections.abc import Callable

from app.domain.adaptation import ActionKind, AttemptEvidence, select_strategy
from app.domain.challenge import SandboxResult
from app.domain.curriculum import CURRICULUM, CurriculumObjective
from app.domain.session_state import InvalidTransition, SessionEvent, SessionState, next_state
from app.integrations.persistence.models import ChallengeRecord, SessionRecord, SubmissionRecord, new_id, now
from app.integrations.persistence.unit_of_work import UnitOfWork
from app.orchestration.ports import ChallengeSource, FeedbackWriter, SandboxError, SandboxRunner, Storyteller
from app.orchestration.snapshot import CaseView, ChallengeView, ObjectiveView, SessionSnapshot, SubmissionView


class GameOrchestrator:
    def __init__(
        self,
        unit_of_work: Callable[[], UnitOfWork],
        challenge_source: ChallengeSource,
        storyteller: Storyteller,
        feedback_writer: FeedbackWriter,
        sandbox: SandboxRunner,
        curriculum: tuple[CurriculumObjective, ...] = CURRICULUM,
    ):
        self._unit_of_work = unit_of_work
        self._challenge_source = challenge_source
        self._storyteller = storyteller
        self._feedback_writer = feedback_writer
        self._sandbox = sandbox
        self._curriculum = curriculum

    # ------------------------------------------------------------ commands

    def start_session(self, learner_name: str) -> str:
        """Create a session on the first topic and prepare its first challenge."""
        session_id = new_id()
        with self._unit_of_work() as uow:
            uow.sessions.add(
                SessionRecord(
                    id=session_id,
                    learner_name=learner_name,
                    state=SessionState.AWAITING_CHALLENGE.value,
                    objective_index=0,
                    difficulty=1,
                    attempts=0,
                    hints_used=0,
                )
            )
            uow.commit()
        self._prepare_challenge(session_id)
        return session_id

    def request_hint(self, session_id: str) -> None:
        """Reveal the next hint of the current challenge, if there is one left."""
        with self._unit_of_work() as uow:
            session = uow.sessions.get(session_id, for_update=True)
            if session.state != SessionState.AWAITING_SUBMISSION.value:
                raise InvalidTransition(f"a hint cannot be requested while the session is in state {session.state}")
            challenge = uow.challenges.get(session.current_challenge_id)
            if session.hints_used < len(challenge.hints):
                session.hints_used += 1
                uow.commit()

    def submit(self, session_id: str, code: str, idempotency_key: str) -> tuple[str, bool]:
        """Register a submission and queue its evaluation.

        Returns (submission id, created). If a submission with the same idempotency
        key already exists it is returned as it is, with created=False: a repeated
        request (double click, network retry) never advances the game twice.
        """
        with self._unit_of_work() as uow:
            session = uow.sessions.get(session_id, for_update=True)
            existing = uow.submissions.find_by_key(session_id, idempotency_key)
            if existing is not None:
                return existing.id, False

            self._apply(session, SessionEvent.SUBMIT)
            submission = SubmissionRecord(
                id=new_id(),
                session_id=session_id,
                challenge_id=session.current_challenge_id,
                idempotency_key=idempotency_key,
                code=code,
                status="queued",
            )
            uow.submissions.add(submission)
            uow.commit()
            return submission.id, True

    def evaluate(self, submission_id: str) -> None:
        """Run a queued submission in the sandbox and record the outcome. Runs in the background."""
        with self._unit_of_work() as uow:
            submission = uow.submissions.get(submission_id)
            if submission.status != "queued":
                return
            challenge = uow.challenges.get(submission.challenge_id)
            code, tests = submission.code, challenge.tests
            title, prompt = challenge.title, challenge.prompt
            submission.status = "running"
            uow.commit()

        try:
            result = self._sandbox.run(code, tests)
        except SandboxError:
            self._abandon_evaluation(submission_id)
            return

        # The tests have decided. The feedback writer only explains their outcome.
        feedback = self._feedback_writer.explain(title, prompt, code, result)

        with self._unit_of_work() as uow:
            submission = uow.submissions.get(submission_id)
            session = uow.sessions.get(submission.session_id, for_update=True)
            session.attempts += 1

            evidence = AttemptEvidence(
                passed=result.all_passed,
                attempts=session.attempts,
                hints_used=session.hints_used,
                difficulty=session.difficulty,
            )
            action = select_strategy(evidence).choose_next_action(evidence)

            submission.status = "completed"
            submission.passed = result.all_passed
            submission.result = _result_to_json(result)
            submission.feedback = feedback
            submission.next_action = action.kind.value
            submission.next_difficulty = action.difficulty
            submission.next_reason = action.reason
            submission.completed_at = now()
            self._apply(session, SessionEvent.EVALUATED)
            uow.commit()

    def continue_session(self, session_id: str) -> None:
        """Leave the feedback screen, applying the action chosen by the adaptation strategy."""
        with self._unit_of_work() as uow:
            session = uow.sessions.get(session_id, for_update=True)

            # A previous attempt to prepare the challenge was interrupted: just try again below.
            if session.state != SessionState.AWAITING_CHALLENGE.value:
                if session.state != SessionState.SHOWING_FEEDBACK.value:
                    raise InvalidTransition(f"cannot continue while the session is in state {session.state}")
                submission = uow.submissions.latest_for_challenge(session.current_challenge_id)
                action = ActionKind(submission.next_action)

                if action is ActionKind.RETRY:
                    self._apply(session, SessionEvent.RETRY)
                elif action is ActionKind.REMEDIATE:
                    session.difficulty = submission.next_difficulty
                    self._apply(session, SessionEvent.NEW_CHALLENGE)
                elif session.objective_index + 1 >= len(self._curriculum):
                    session.closing_narrative = self._storyteller.conclude(session.learner_name)
                    self._apply(session, SessionEvent.FINISH)
                else:
                    session.objective_index += 1
                    session.difficulty = submission.next_difficulty
                    self._apply(session, SessionEvent.NEW_CHALLENGE)
                uow.commit()

        self._prepare_challenge(session_id)

    def recover_interrupted_evaluations(self) -> int:
        """Called at start-up: evaluations cut short by a crash are released, so no session stays blocked."""
        with self._unit_of_work() as uow:
            submission_ids = [submission.id for submission in uow.submissions.list_unfinished()]
        for submission_id in submission_ids:
            self._abandon_evaluation(submission_id)
        return len(submission_ids)

    # -------------------------------------------------------------- queries

    def get_snapshot(self, session_id: str) -> SessionSnapshot:
        with self._unit_of_work() as uow:
            session = uow.sessions.get(session_id)
            completed = session.state == SessionState.COMPLETED.value
            objective = None if completed else self._curriculum[session.objective_index]

            challenge_view = None
            submission_view = None
            if session.current_challenge_id is not None and not completed:
                challenge = uow.challenges.get(session.current_challenge_id)
                challenge_view = ChallengeView(
                    id=challenge.id,
                    title=challenge.title,
                    narrative=challenge.narrative,
                    prompt=challenge.prompt,
                    starter_code=challenge.starter_code,
                    difficulty=challenge.difficulty,
                    source=challenge.source,
                    hints_total=len(challenge.hints),
                    hints_revealed=list(challenge.hints[: session.hints_used]),
                )
                submission = uow.submissions.latest_for_challenge(challenge.id)
                if submission is not None:
                    submission_view = _submission_view(submission)

            return SessionSnapshot(
                id=session.id,
                learner_name=session.learner_name,
                state=session.state,
                objective_index=len(self._curriculum) if completed else session.objective_index,
                objectives_total=len(self._curriculum),
                attempts=session.attempts,
                objective=None if objective is None else ObjectiveView(objective.id, objective.title, objective.room, objective.description),
                challenge=challenge_view,
                last_submission=submission_view,
                closing_narrative=session.closing_narrative,
                rooms=[item.room for item in self._curriculum],
            )

    # ------------------------------------------------------------- internals

    def _apply(self, session: SessionRecord, event: SessionEvent) -> None:
        """The single place where the session state changes: always through the state machine."""
        session.state = next_state(SessionState(session.state), event).value

    def _prepare_challenge(self, session_id: str) -> None:
        """Get story and challenge for the current topic and publish them to the learner."""
        with self._unit_of_work() as uow:
            session = uow.sessions.get(session_id)
            if session.state != SessionState.AWAITING_CHALLENGE.value:
                return
            objective = self._curriculum[session.objective_index]
            difficulty = session.difficulty
            learner_name = session.learner_name
            used_keys = uow.challenges.keys_for_session(session_id)

        # Slow part (it will involve the AI agents): no transaction is open here.
        spec = self._challenge_source.get_challenge(objective, difficulty, used_keys)
        narrative = self._storyteller.introduce(objective, learner_name)

        with self._unit_of_work() as uow:
            session = uow.sessions.get(session_id, for_update=True)
            if session.state != SessionState.AWAITING_CHALLENGE.value:
                return  # another request already published a challenge
            challenge = ChallengeRecord(
                id=new_id(),
                session_id=session_id,
                key=spec.key,
                objective_id=spec.objective_id,
                difficulty=spec.difficulty,
                title=spec.title,
                narrative=narrative,
                prompt=spec.prompt,
                starter_code=spec.starter_code,
                tests=spec.tests,
                reference_solution=spec.reference_solution,
                hints=list(spec.hints),
                source=spec.source,
            )
            uow.challenges.add(challenge)
            session.current_challenge_id = challenge.id
            session.attempts = 0
            session.hints_used = 0
            self._apply(session, SessionEvent.CHALLENGE_READY)
            uow.commit()

    def _abandon_evaluation(self, submission_id: str) -> None:
        """The sandbox gave no verdict: mark the job as failed and let the learner submit again."""
        with self._unit_of_work() as uow:
            submission = uow.submissions.get(submission_id)
            session = uow.sessions.get(submission.session_id, for_update=True)
            submission.status = "failed"
            submission.feedback = "Non è stato possibile eseguire il codice per un problema tecnico. Riprova tra poco."
            submission.completed_at = now()
            if session.state == SessionState.EVALUATION_IN_PROGRESS.value:
                self._apply(session, SessionEvent.EVALUATION_FAILED)
            uow.commit()


def _result_to_json(result: SandboxResult) -> dict:
    return {
        "status": result.status,
        "passed": result.passed,
        "failed": result.failed,
        "total": result.total,
        "cases": [{"name": case.name, "outcome": case.outcome, "message": case.message} for case in result.cases],
    }


def _submission_view(submission: SubmissionRecord) -> SubmissionView:
    result = submission.result or {}
    return SubmissionView(
        id=submission.id,
        status=submission.status,
        code=submission.code,
        passed=submission.passed,
        passed_count=result.get("passed", 0),
        total_count=result.get("total", 0),
        cases=[CaseView(case["name"], case["outcome"], case["message"]) for case in result.get("cases", [])],
        feedback=submission.feedback,
        next_action=submission.next_action,
    )
