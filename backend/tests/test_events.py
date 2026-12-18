"""Observer pattern: the orchestrator publishes, observers react, a broken observer harms nobody."""

from app.domain.challenge import ConditionalChallenge, LoopChallenge
from app.domain.challenge_factory import creator_for
from app.domain.fallback_challenges import FALLBACK_CHALLENGES
from app.observability.events import EventPublisher, GameEvent, GameObserver, MetricsObserver
from tests.conftest import FAILED, PASSED


class Recorder(GameObserver):
    def __init__(self):
        self.events = []

    def on_game_event(self, event):
        self.events.append(event)


class Broken(GameObserver):
    def on_game_event(self, event):
        raise RuntimeError("observer bug")


def test_every_subscriber_receives_the_event_even_if_another_one_fails():
    publisher, recorder = EventPublisher(), Recorder()
    publisher.subscribe(Broken())
    publisher.subscribe(recorder)

    publisher.publish(GameEvent("AttemptEvaluated", "s1", {"passed": True}))
    assert [event.type for event in recorder.events] == ["AttemptEvaluated"]

    publisher.unsubscribe(recorder)
    publisher.publish(GameEvent("AttemptEvaluated", "s1", {"passed": True}))
    assert len(recorder.events) == 1


def test_orchestrator_publishes_the_story_of_a_turn(orchestrator, sandbox):
    recorder, metrics = Recorder(), MetricsObserver()
    orchestrator._events.subscribe(recorder)
    orchestrator._events.subscribe(metrics)
    sandbox.will_return(FAILED, PASSED)

    session_id = orchestrator.start_session("Ada")
    orchestrator.request_hint(session_id)
    for key in ("key-0001", "key-0002"):
        submission_id, _ = orchestrator.submit(session_id, "code", key)
        orchestrator.evaluate(submission_id)
        orchestrator.continue_session(session_id)

    assert [event.type for event in recorder.events] == [
        "SessionStarted", "ChallengePublished", "HintRevealed",
        "SubmissionReceived", "AttemptEvaluated",
        "SubmissionReceived", "AttemptEvaluated", "ChallengePublished",
    ]
    assert {event.session_id for event in recorder.events} == {session_id}

    evaluated = [event.payload for event in recorder.events if event.type == "AttemptEvaluated"]
    assert [(payload["passed"], payload["next_action"]) for payload in evaluated] == [(False, "retry"), (True, "advance")]
    # Events carry facts for the audit trail, never the learner's code or name.
    assert all("code" not in event.payload and "learner_name" not in event.payload for event in recorder.events)

    counters = metrics.snapshot()
    assert (counters["attempts.failed"], counters["attempts.passed"], counters["challenges.fallback"]) == (1, 1, 2)


def test_factory_method_builds_the_challenge_class_of_each_topic():
    fields = dict(key="k", difficulty=9, title=" T ", prompt="p", starter_code="pass", tests="t", reference_solution="pass", hints=["h"], source="generated")

    loop = creator_for("loops").build(**fields)
    assert isinstance(loop, LoopChallenge)
    assert isinstance(creator_for("conditionals").build(**fields), ConditionalChallenge)
    assert (loop.objective_id, loop.difficulty, loop.title) == ("loops", 3, "T")  # common steps: clamp and clean
    assert loop.topic_violations()  # "pass" contains no loop


def test_every_curated_challenge_respects_the_rules_of_its_topic():
    assert [challenge.key for challenge in FALLBACK_CHALLENGES if challenge.topic_violations()] == []
