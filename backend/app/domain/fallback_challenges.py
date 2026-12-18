"""Curated exercises written by hand: three difficulty levels for each curriculum topic.

They are the safety net of the game. When the Challenge Designer agent is not
available, or keeps producing invalid exercises, the learner gets one of these.
A test (tests/test_fallback_challenges.py) checks that every reference solution
passes its own tests.
"""

from app.domain.challenge import ChallengeSpec
from app.domain.challenge_factory import creator_for


def _challenge(objective_id, difficulty, title, prompt, starter_code, tests, reference_solution, hints) -> ChallengeSpec:
    return creator_for(objective_id).build(
        key=f"fallback-{objective_id}-{difficulty}",
        difficulty=difficulty,
        title=title,
        prompt=prompt,
        starter_code=starter_code,
        tests=tests,
        reference_solution=reference_solution,
        hints=hints,
        source="fallback",
    )


FALLBACK_CHALLENGES: tuple[ChallengeSpec, ...] = (
    # ------------------------------------------------------------ variables
    _challenge(
        "variables", 1, "L'area del portone",
        "Scrivi la funzione `area_rettangolo(base, altezza)` che restituisce l'area di un rettangolo.",
        "def area_rettangolo(base, altezza):\n    # scrivi qui il tuo codice\n    pass\n",
        "from solution import area_rettangolo\n\n\n"
        "def test_numeri_interi():\n    assert area_rettangolo(3, 4) == 12\n\n\n"
        "def test_lato_zero():\n    assert area_rettangolo(0, 5) == 0\n\n\n"
        "def test_numeri_decimali():\n    assert area_rettangolo(2.5, 2) == 5.0\n",
        "def area_rettangolo(base, altezza):\n    return base * altezza\n",
        ["L'area di un rettangolo è base per altezza.", "Usa l'operatore * e ricordati di scrivere `return`."],
    ),
    _challenge(
        "variables", 2, "La clessidra",
        "Scrivi la funzione `converti_secondi(secondi)` che restituisce una tupla `(minuti, secondi_rimanenti)`. "
        "Esempio: `converti_secondi(125)` restituisce `(2, 5)`.",
        "def converti_secondi(secondi):\n    # scrivi qui il tuo codice\n    pass\n",
        "from solution import converti_secondi\n\n\n"
        "def test_esempio():\n    assert converti_secondi(125) == (2, 5)\n\n\n"
        "def test_meno_di_un_minuto():\n    assert converti_secondi(59) == (0, 59)\n\n\n"
        "def test_minuti_esatti():\n    assert converti_secondi(180) == (3, 0)\n",
        "def converti_secondi(secondi):\n    minuti = secondi // 60\n    resto = secondi % 60\n    return minuti, resto\n",
        ["La divisione intera `//` dice quanti minuti interi ci sono.", "L'operatore `%` restituisce il resto della divisione."],
    ),
    _challenge(
        "variables", 3, "La bilancia dei tre pesi",
        "Scrivi la funzione `media_tre(a, b, c)` che restituisce la media dei tre numeri, arrotondata a due cifre decimali.",
        "def media_tre(a, b, c):\n    # scrivi qui il tuo codice\n    pass\n",
        "from solution import media_tre\n\n\n"
        "def test_media_intera():\n    assert media_tre(1, 2, 3) == 2.0\n\n\n"
        "def test_arrotondamento():\n    assert media_tre(1, 1, 2) == 1.33\n\n\n"
        "def test_numeri_negativi():\n    assert media_tre(-3, 0, 3) == 0.0\n",
        "def media_tre(a, b, c):\n    media = (a + b + c) / 3\n    return round(media, 2)\n",
        ["Somma i tre numeri tra parentesi prima di dividere per 3.", "La funzione `round(valore, 2)` arrotonda a due cifre decimali."],
    ),
    # --------------------------------------------------------- conditionals
    _challenge(
        "conditionals", 1, "La lanterna dei numeri pari",
        "Scrivi la funzione `e_pari(numero)` che restituisce `True` se il numero è pari, `False` altrimenti.",
        "def e_pari(numero):\n    # scrivi qui il tuo codice\n    pass\n",
        "from solution import e_pari\n\n\n"
        "def test_pari():\n    assert e_pari(4) is True\n\n\n"
        "def test_dispari():\n    assert e_pari(7) is False\n\n\n"
        "def test_zero():\n    assert e_pari(0) is True\n",
        "def e_pari(numero):\n    if numero % 2 == 0:\n        return True\n    else:\n        return False\n",
        ["Un numero è pari se il resto della divisione per 2 è zero.", "Il resto si calcola con `numero % 2`."],
    ),
    _challenge(
        "conditionals", 2, "Il registro del maestro",
        "Scrivi la funzione `giudizio(voto)` che trasforma un voto in trentesimi in un giudizio: "
        "sotto 18 `\"insufficiente\"`, da 18 a 23 `\"sufficiente\"`, da 24 a 27 `\"buono\"`, da 28 in su `\"ottimo\"`.",
        "def giudizio(voto):\n    # scrivi qui il tuo codice\n    pass\n",
        "from solution import giudizio\n\n\n"
        "def test_insufficiente():\n    assert giudizio(17) == \"insufficiente\"\n\n\n"
        "def test_sufficiente():\n    assert giudizio(18) == \"sufficiente\"\n    assert giudizio(23) == \"sufficiente\"\n\n\n"
        "def test_buono():\n    assert giudizio(24) == \"buono\"\n    assert giudizio(27) == \"buono\"\n\n\n"
        "def test_ottimo():\n    assert giudizio(28) == \"ottimo\"\n    assert giudizio(30) == \"ottimo\"\n",
        "def giudizio(voto):\n    if voto < 18:\n        return \"insufficiente\"\n    elif voto < 24:\n        return \"sufficiente\"\n"
        "    elif voto < 28:\n        return \"buono\"\n    else:\n        return \"ottimo\"\n",
        ["Usa una catena `if` / `elif` / `else`, partendo dai voti più bassi.", "Con `elif voto < 24` sai già che il voto è almeno 18."],
    ),
    _challenge(
        "conditionals", 3, "Il calendario della Torre",
        "Scrivi la funzione `e_bisestile(anno)` che restituisce `True` se l'anno è bisestile. "
        "Un anno è bisestile se è divisibile per 4, ma non per 100, a meno che non sia divisibile per 400.",
        "def e_bisestile(anno):\n    # scrivi qui il tuo codice\n    pass\n",
        "from solution import e_bisestile\n\n\n"
        "def test_divisibile_per_4():\n    assert e_bisestile(2024) is True\n\n\n"
        "def test_non_divisibile_per_4():\n    assert e_bisestile(2023) is False\n\n\n"
        "def test_secolo_non_bisestile():\n    assert e_bisestile(1900) is False\n\n\n"
        "def test_secolo_bisestile():\n    assert e_bisestile(2000) is True\n",
        "def e_bisestile(anno):\n    if anno % 400 == 0:\n        return True\n    if anno % 100 == 0:\n        return False\n    return anno % 4 == 0\n",
        ["Controlla prima il caso più particolare: la divisibilità per 400.", "Dopo il 400 controlla il 100, e solo alla fine il 4."],
    ),
    # ---------------------------------------------------------------- loops
    _challenge(
        "loops", 1, "I gradini da contare",
        "Scrivi la funzione `somma_fino_a(n)` che restituisce la somma dei numeri interi da 1 a `n` (compreso). "
        "Se `n` è 0 restituisce 0.",
        "def somma_fino_a(n):\n    # scrivi qui il tuo codice\n    pass\n",
        "from solution import somma_fino_a\n\n\n"
        "def test_cinque():\n    assert somma_fino_a(5) == 15\n\n\n"
        "def test_uno():\n    assert somma_fino_a(1) == 1\n\n\n"
        "def test_zero():\n    assert somma_fino_a(0) == 0\n",
        "def somma_fino_a(n):\n    totale = 0\n    for numero in range(1, n + 1):\n        totale = totale + numero\n    return totale\n",
        ["Crea una variabile `totale` che parte da 0 e aggiungi un numero a ogni giro.", "`range(1, n + 1)` produce i numeri da 1 a n compreso."],
    ),
    _challenge(
        "loops", 2, "L'eco delle vocali",
        "Scrivi la funzione `conta_vocali(testo)` che restituisce quante vocali (a, e, i, o, u) contiene il testo, "
        "senza distinguere tra maiuscole e minuscole.",
        "def conta_vocali(testo):\n    # scrivi qui il tuo codice\n    pass\n",
        "from solution import conta_vocali\n\n\n"
        "def test_parola():\n    assert conta_vocali(\"torre\") == 2\n\n\n"
        "def test_maiuscole():\n    assert conta_vocali(\"AIUOLE\") == 5\n\n\n"
        "def test_nessuna_vocale():\n    assert conta_vocali(\"xyz\") == 0\n\n\n"
        "def test_testo_vuoto():\n    assert conta_vocali(\"\") == 0\n",
        "def conta_vocali(testo):\n    conteggio = 0\n    for lettera in testo.lower():\n        if lettera in \"aeiou\":\n            conteggio += 1\n    return conteggio\n",
        ["Scorri il testo una lettera alla volta con un ciclo `for`.", "`testo.lower()` trasforma tutto in minuscolo; `lettera in \"aeiou\"` dice se è una vocale."],
    ),
    _challenge(
        "loops", 3, "La spirale del fattoriale",
        "Scrivi la funzione `fattoriale(n)` che restituisce il fattoriale di `n` (il prodotto dei numeri da 1 a n) "
        "usando un ciclo. Il fattoriale di 0 è 1.",
        "def fattoriale(n):\n    # scrivi qui il tuo codice\n    pass\n",
        "from solution import fattoriale\n\n\n"
        "def test_cinque():\n    assert fattoriale(5) == 120\n\n\n"
        "def test_uno():\n    assert fattoriale(1) == 1\n\n\n"
        "def test_zero():\n    assert fattoriale(0) == 1\n\n\n"
        "def test_dieci():\n    assert fattoriale(10) == 3628800\n",
        "def fattoriale(n):\n    risultato = 1\n    for numero in range(2, n + 1):\n        risultato = risultato * numero\n    return risultato\n",
        ["Parti da `risultato = 1`, non da 0: moltiplicare per 0 dà sempre 0.", "Moltiplica `risultato` per ogni numero da 2 a n."],
    ),
    # ------------------------------------------------------------ functions
    _challenge(
        "functions", 1, "L'incantesimo del saluto",
        "Scrivi la funzione `saluta(nome)` che restituisce la stringa `\"Ciao, <nome>!\"`. "
        "Esempio: `saluta(\"Ada\")` restituisce `\"Ciao, Ada!\"`.",
        "def saluta(nome):\n    # scrivi qui il tuo codice\n    pass\n",
        "from solution import saluta\n\n\n"
        "def test_ada():\n    assert saluta(\"Ada\") == \"Ciao, Ada!\"\n\n\n"
        "def test_altro_nome():\n    assert saluta(\"Linus\") == \"Ciao, Linus!\"\n",
        "def saluta(nome):\n    return f\"Ciao, {nome}!\"\n",
        ["La funzione deve restituire la stringa con `return`, non stamparla con `print`.", "Puoi unire le stringhe con `+` oppure usare una f-string: `f\"Ciao, {nome}!\"`."],
    ),
    _challenge(
        "functions", 2, "L'incantesimo con valore predefinito",
        "Scrivi la funzione `potenza(base, esponente=2)` che restituisce `base` elevato a `esponente`. "
        "Se l'esponente non viene indicato, la funzione calcola il quadrato.",
        "def potenza(base, esponente):\n    # scrivi qui il tuo codice (attenzione al valore predefinito)\n    pass\n",
        "from solution import potenza\n\n\n"
        "def test_quadrato_predefinito():\n    assert potenza(5) == 25\n\n\n"
        "def test_esponente_indicato():\n    assert potenza(2, 10) == 1024\n\n\n"
        "def test_esponente_zero():\n    assert potenza(7, 0) == 1\n",
        "def potenza(base, esponente=2):\n    return base ** esponente\n",
        ["Un parametro ha un valore predefinito se nella definizione scrivi `esponente=2`.", "L'operatore di elevamento a potenza è `**`."],
    ),
    _challenge(
        "functions", 3, "L'incantesimo che ne richiama un altro",
        "Scrivi la funzione `applica_due_volte(funzione, valore)` che applica `funzione` a `valore` e poi di nuovo al risultato. "
        "Esempio: se `raddoppia(x)` restituisce `x * 2`, allora `applica_due_volte(raddoppia, 3)` restituisce `12`.",
        "def applica_due_volte(funzione, valore):\n    # scrivi qui il tuo codice\n    pass\n",
        "from solution import applica_due_volte\n\n\n"
        "def raddoppia(x):\n    return x * 2\n\n\n"
        "def test_raddoppia():\n    assert applica_due_volte(raddoppia, 3) == 12\n\n\n"
        "def test_funzione_su_testo():\n    assert applica_due_volte(str.upper, \"abc\") == \"ABC\"\n\n\n"
        "def test_lambda():\n    assert applica_due_volte(lambda x: x + 1, 0) == 2\n",
        "def applica_due_volte(funzione, valore):\n    primo = funzione(valore)\n    return funzione(primo)\n",
        ["Una funzione ricevuta come parametro si chiama come tutte le altre: `funzione(valore)`.", "Salva il primo risultato in una variabile e passalo di nuovo a `funzione`."],
    ),
    # ---------------------------------------------------------------- lists
    _challenge(
        "lists", 1, "Il volume più grande",
        "Scrivi la funzione `massimo(numeri)` che restituisce il numero più grande di una lista non vuota, "
        "scorrendo la lista con un ciclo.",
        "def massimo(numeri):\n    # scrivi qui il tuo codice\n    pass\n",
        "from solution import massimo\n\n\n"
        "def test_lista_mista():\n    assert massimo([3, 9, 2]) == 9\n\n\n"
        "def test_numeri_negativi():\n    assert massimo([-5, -2, -9]) == -2\n\n\n"
        "def test_un_solo_elemento():\n    assert massimo([4]) == 4\n",
        "def massimo(numeri):\n    piu_grande = numeri[0]\n    for numero in numeri:\n        if numero > piu_grande:\n            piu_grande = numero\n    return piu_grande\n",
        ["Parti dal primo elemento, `numeri[0]`, come candidato.", "Scorri la lista: se trovi un numero più grande del candidato, sostituiscilo."],
    ),
    _challenge(
        "lists", 2, "Lo scaffale dei pari",
        "Scrivi la funzione `solo_pari(numeri)` che restituisce una nuova lista con i soli numeri pari, nello stesso ordine.",
        "def solo_pari(numeri):\n    # scrivi qui il tuo codice\n    pass\n",
        "from solution import solo_pari\n\n\n"
        "def test_lista_mista():\n    assert solo_pari([1, 2, 3, 4, 6]) == [2, 4, 6]\n\n\n"
        "def test_nessun_pari():\n    assert solo_pari([1, 3, 5]) == []\n\n\n"
        "def test_lista_vuota():\n    assert solo_pari([]) == []\n",
        "def solo_pari(numeri):\n    risultato = []\n    for numero in numeri:\n        if numero % 2 == 0:\n            risultato.append(numero)\n    return risultato\n",
        ["Crea una lista vuota e aggiungi gli elementi giusti con `append`.", "Un numero è pari se `numero % 2 == 0`."],
    ),
    _challenge(
        "lists", 3, "Il catalogo senza doppioni",
        "Scrivi la funzione `senza_duplicati(elementi)` che restituisce una nuova lista senza elementi ripetuti, "
        "mantenendo l'ordine della prima comparsa. Esempio: `[3, 1, 3, 2, 1]` diventa `[3, 1, 2]`.",
        "def senza_duplicati(elementi):\n    # scrivi qui il tuo codice\n    pass\n",
        "from solution import senza_duplicati\n\n\n"
        "def test_esempio():\n    assert senza_duplicati([3, 1, 3, 2, 1]) == [3, 1, 2]\n\n\n"
        "def test_parole():\n    assert senza_duplicati([\"a\", \"b\", \"a\"]) == [\"a\", \"b\"]\n\n\n"
        "def test_senza_ripetizioni():\n    assert senza_duplicati([1, 2, 3]) == [1, 2, 3]\n\n\n"
        "def test_lista_vuota():\n    assert senza_duplicati([]) == []\n",
        "def senza_duplicati(elementi):\n    risultato = []\n    for elemento in elementi:\n        if elemento not in risultato:\n            risultato.append(elemento)\n    return risultato\n",
        ["Costruisci una nuova lista aggiungendo un elemento alla volta.", "Prima di aggiungere, controlla con `not in` che l'elemento non sia già nella nuova lista."],
    ),
)
