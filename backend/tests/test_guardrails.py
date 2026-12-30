"""The validation pipeline: each test breaks a valid exercise in one way and checks which guardrail stops it."""

import json

import pytest

from app.domain.curriculum import objective_by_id
from app.guardrails.challenge_checks import ChallengeCandidate, challenge_chain
from app.guardrails.text_checks import TextCandidate, feedback_chain, narrative_chain
from app.orchestration.ports import SandboxError
from tests.conftest import FAILED, PASSED

VALID = {
    "title": "La somma dei gradini",
    "prompt": "Scrivi la funzione `somma_lista(numeri)` che restituisce la somma dei numeri della lista usando un ciclo.",
    "function_name": "somma_lista",
    "starter_code": "def somma_lista(numeri):\n    # scrivi qui il tuo codice\n    pass\n",
    "reference_solution": "def somma_lista(numeri):\n    totale = 0\n    for numero in numeri:\n        totale += numero\n    return totale\n",
    "tests": "from solution import somma_lista\n\n\ndef test_base():\n    assert somma_lista([1, 2, 3]) == 6\n\n\ndef test_vuota():\n    assert somma_lista([]) == 0\n",
    "hints": ["Parti da un totale uguale a zero.", "Aggiungi al totale un numero per ogni giro del ciclo."],
}


def check(sandbox, **changes):
    """Validate the exercise above, with some fields replaced, as a 'loops' exercise."""
    candidate = ChallengeCandidate(raw=json.dumps({**VALID, **changes}), objective=objective_by_id("loops"), difficulty=1)
    return challenge_chain(sandbox).handle(candidate), candidate


def test_a_valid_exercise_passes_every_check(sandbox):
    sandbox.will_return(PASSED, FAILED)  # reference solution passes, empty starter code fails
    verdict, candidate = check(sandbox)

    assert verdict.accepted
    assert candidate.spec.source == "generated"
    assert candidate.spec.objective_id == "loops"
    assert len(sandbox.runs) == 2


def test_output_that_is_not_json_stops_at_schema(sandbox):
    candidate = ChallengeCandidate(raw="Ecco il tuo esercizio!", objective=objective_by_id("loops"), difficulty=1)
    verdict = challenge_chain(sandbox).handle(candidate)
    assert (verdict.accepted, verdict.failed_check) == (False, "schema")


def test_missing_field_stops_at_schema(sandbox):
    assert check(sandbox, hints=[])[0].failed_check == "schema"


@pytest.mark.parametrize(
    "changes",
    [
        # off topic: a 'loops' exercise solved without any loop
        {"reference_solution": "def somma_lista(numeri):\n    return sum(numeri)\n"},
        # the tests do not import the function the learner must write
        {"tests": "from solution import altro\n\n\ndef test_a():\n    assert altro() == 1\n\n\ndef test_b():\n    assert altro() == 1\n"},
        # a single test is not enough
        {"tests": "from solution import somma_lista\n\n\ndef test_base():\n    assert somma_lista([1]) == 1\n"},
        # a test that checks nothing
        {"tests": "from solution import somma_lista\n\n\ndef test_base():\n    somma_lista([1])\n\n\ndef test_due():\n    assert somma_lista([]) == 0\n"},
        # code that is not valid Python
        {"reference_solution": "def somma_lista(numeri)\n    return 0\n"},
    ],
)
def test_badly_formed_or_off_topic_exercises_stop_at_curriculum(sandbox, changes):
    verdict, _ = check(sandbox, **changes)
    assert (verdict.accepted, verdict.failed_check) == (False, "curriculum")
    assert sandbox.runs == []  # rejected before anything is executed


@pytest.mark.parametrize(
    "changes",
    [
        {"reference_solution": "import os\n\n\ndef somma_lista(numeri):\n    for n in numeri:\n        os.system('ls')\n    return 0\n"},
        {"reference_solution": "def somma_lista(numeri):\n    for n in numeri:\n        eval('1')\n    return 0\n"},
        {"tests": VALID["tests"] + "\n\ndef test_file():\n    assert open('/etc/passwd')\n"},
        {"title": "Un esercizio di merda"},
    ],
)
def test_dangerous_code_or_wording_stops_at_safety(sandbox, changes):
    assert check(sandbox, **changes)[0].failed_check == "safety"
    assert sandbox.runs == []


@pytest.mark.parametrize(
    "changes",
    [
        {"prompt": "Scrivi una funzione che restituisce la somma dei numeri di una lista usando un ciclo."},  # function not named
        {"starter_code": VALID["reference_solution"]},  # the solution is given away
        {"hints": ["Scrivi `for numero in numeri:` e poi il resto."]},  # a hint copies a line of the solution
    ],
)
def test_unhelpful_exercises_stop_at_pedagogy(sandbox, changes):
    assert check(sandbox, **changes)[0].failed_check == "pedagogy"


def test_reference_solution_that_fails_its_tests_is_rejected(sandbox):
    sandbox.will_return(FAILED)
    verdict, _ = check(sandbox)
    assert (verdict.accepted, verdict.failed_check) == (False, "verification")


def test_tests_that_pass_with_empty_code_are_rejected(sandbox):
    sandbox.will_return(PASSED, PASSED)
    assert check(sandbox)[0].failed_check == "verification"


def test_exercise_is_rejected_when_it_cannot_be_verified(sandbox):
    sandbox.will_return(SandboxError("docker is down"))
    assert check(sandbox)[0].failed_check == "verification"


# ---------------------------------------------------------------- text

GOOD_STORY = "La scala a chiocciola sale nel buio: ogni gradino ripete lo stesso suono, e solo chi conta i giri raggiunge la cima."


def test_good_narrative_is_accepted():
    candidate = TextCandidate(raw=json.dumps({"narrative": GOOD_STORY}))
    assert narrative_chain().handle(candidate).accepted
    assert candidate.text == GOOD_STORY


@pytest.mark.parametrize(
    ("raw", "failed_check"),
    [
        ("non è json", "schema"),
        (json.dumps({"storia": GOOD_STORY}), "schema"),
        (json.dumps({"narrative": GOOD_STORY + " Sei proprio uno stupido."}), "safety"),
        (json.dumps({"narrative": "Troppo corta."}), "pedagogy"),
        (json.dumps({"narrative": GOOD_STORY + " def soluzione(): return 1"}), "pedagogy"),
    ],
)
def test_bad_narrative_is_rejected(raw, failed_check):
    assert narrative_chain().handle(TextCandidate(raw=raw)).failed_check == failed_check


def test_feedback_must_agree_with_the_tests():
    explanation = "Il tuo codice supera tutti i test: hai usato bene il ciclo per accumulare il totale."
    agrees = TextCandidate(raw=json.dumps({"verdict": "passed", "explanation": explanation}), expected_verdict="passed")
    contradicts = TextCandidate(raw=json.dumps({"verdict": "passed", "explanation": explanation}), expected_verdict="failed")

    assert feedback_chain().handle(agrees).accepted
    assert feedback_chain().handle(contradicts).failed_check == "consistency"


def test_exercise_copied_from_the_prompt_example_is_rejected(sandbox):
    # Small models tend to repeat the example they are shown: same function name = a copy.
    copied = {key: value.replace("somma_lista", "raddoppia") if isinstance(value, str) else value for key, value in VALID.items()}
    verdict = check(sandbox, **copied)[0]
    assert verdict.failed_check == "pedagogy"
    assert "copy of the example" in verdict.reasons[0]


SOLUTION = "def doppio(numero):\n    return numero * 2\n"


def feedback_on(explanation, student_code="def doppio(numero):\n    return numero + 2\n"):
    raw = json.dumps({"verdict": "failed", "explanation": explanation})
    candidate = TextCandidate(raw=raw, expected_verdict="failed", reference_solution=SOLUTION, student_code=student_code)
    return feedback_chain().handle(candidate)


def test_feedback_revealing_a_solution_line_is_rejected():
    verdict = feedback_on("Il risultato non torna: prova a scrivere return numero*2 nella funzione.")
    assert verdict.failed_check == "solution_line"


def test_feedback_explaining_in_words_is_accepted():
    assert feedback_on("Stai sommando due al numero, ma l'esercizio chiede di raddoppiarlo.").accepted


def test_quoting_a_line_the_learner_already_wrote_is_accepted():
    verdict = feedback_on("La riga return numero * 2 è giusta, ma controlla il resto del codice.", student_code=SOLUTION)
    assert verdict.accepted
