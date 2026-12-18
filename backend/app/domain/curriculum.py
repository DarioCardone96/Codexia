"""The curriculum: the finite, hand-written list of topics of the game.

The AI can generate variants of the exercises, but it can never add or change
a topic: the path through the Tower is decided here.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class CurriculumObjective:
    id: str
    title: str
    room: str  # the floor of the Tower dedicated to this topic
    description: str  # what the learner must be able to do
    story: str  # curated narrative, used when the Game Master agent is not available


MIN_DIFFICULTY = 1
MAX_DIFFICULTY = 3

CURRICULUM: tuple[CurriculumObjective, ...] = (
    CurriculumObjective(
        id="variables",
        title="Variabili ed espressioni",
        room="L'Atrio delle Variabili",
        description="Usare variabili, operatori aritmetici e restituire il risultato di un'espressione.",
        story=(
            "Le porte della Torre degli Algoritmi si chiudono alle tue spalle. Nell'atrio, "
            "scaffali di ampolle etichettate conservano numeri e parole: sono le variabili. "
            "Un guardiano di pietra ti sbarra la scala e attende un calcolo esatto."
        ),
    ),
    CurriculumObjective(
        id="conditionals",
        title="Condizioni (if / elif / else)",
        room="La Sala dei Bivi",
        description="Scegliere tra strade diverse con if, elif ed else e con gli operatori di confronto.",
        story=(
            "Al secondo piano il corridoio si divide di continuo. Su ogni bivio una lanterna "
            "si accende solo se la condizione giusta è vera: chi sceglie a caso torna al punto di partenza."
        ),
    ),
    CurriculumObjective(
        id="loops",
        title="Cicli (for / while)",
        room="La Scala a Chiocciola",
        description="Ripetere un'operazione con for e while, accumulando un risultato.",
        story=(
            "Una scala a chiocciola sale senza fine. Ogni gradino ripete lo stesso gesto: "
            "solo chi sa dire alla scala quante volte girare, e quando fermarsi, arriva in cima."
        ),
    ),
    CurriculumObjective(
        id="functions",
        title="Funzioni",
        room="L'Officina degli Incantesimi",
        description="Definire funzioni con parametri, valori predefiniti e valore di ritorno.",
        story=(
            "Nell'officina gli incantesimi si scrivono una volta sola e si richiamano per nome. "
            "L'artigiana ti porge una pergamena bianca: tocca a te dare forma a un nuovo incantesimo."
        ),
    ),
    CurriculumObjective(
        id="lists",
        title="Liste",
        room="La Biblioteca delle Liste",
        description="Scorrere, filtrare e costruire liste.",
        story=(
            "All'ultimo piano i volumi sono disposti in lunghe file ordinate. Il bibliotecario "
            "ti affida uno scaffale: mettere ordine tra i suoi elementi apre l'ultima porta della Torre."
        ),
    ),
)


def objective_by_id(objective_id: str) -> CurriculumObjective:
    for objective in CURRICULUM:
        if objective.id == objective_id:
            return objective
    raise KeyError(objective_id)
