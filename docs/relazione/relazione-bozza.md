# Codexia — Relazione finale (BOZZA in italiano)

**Proposta 6 – Agentic Game Master for Adaptive Serious Games**
Software Architecture and Pattern Design – A.A. 2026/2027 – Politecnico di Bari, DEI
Gruppo Extra: Dario Cardone (portavoce), Gabriele De Luca, Angelo Giovinazzo, Tomas Colacicco
Repository: https://github.com/DarioCardone96/Codexia

> **Stato della bozza.** Il testo è completo nella struttura richiesta dalla consegna. I punti
> segnati con **[DA COMPLETARE]** aspettano dati o decisioni del gruppo. I numeri del capitolo 6
> sono misure preliminari su un solo PC e vanno rifatti con la configurazione finale.
> La versione da consegnare sarà in inglese e in PDF.

---

## 1. Introduzione

Codexia è un serious game web per imparare a programmare in Python. Lo studente sale i cinque
piani di una torre: a ogni piano legge un pezzo di storia, riceve una sfida di programmazione,
scrive il codice e ottiene una spiegazione dell'esito. Ogni piano corrisponde a un argomento:
variabili, condizioni, cicli, funzioni, liste.

Storia, esercizi e spiegazioni sono prodotti da tre agenti basati su un modello linguistico (LLM):

- **Game Master**, che racconta la storia;
- **Challenge Designer**, che propone l'esercizio insieme ai test automatici e a una soluzione di riferimento;
- **Evaluator**, che spiega allo studente l'esito dei test.

Il problema affrontato è che un LLM può produrre testo scorrevole ma sbagliato: un esercizio
fuori argomento, un test incoerente, una spiegazione che contraddice il risultato. In un contesto
didattico questo è inaccettabile. L'obiettivo del progetto è quindi trattare
**l'affidabilità come una proprietà dell'architettura**, non come un controllo fatto a posteriori.
In concreto:

- un **orchestratore** scritto in codice normale è l'unico a modificare lo stato della partita;
  gli agenti propongono soltanto e non comunicano mai tra loro;
- ogni output degli agenti passa una **catena di controlli** (guardrail) prima di arrivare allo studente;
- la correttezza è decisa in modo **oggettivo**: la soluzione di riferimento deve superare i test
  generati, e il codice dello studente è giudicato dagli stessi test, eseguiti in una **sandbox** isolata;
- se la generazione fallisce si usa un **contenuto di riserva** scritto a mano, così il gioco non si blocca;
- ogni interazione con gli agenti è **registrata** e la loro qualità è **misurabile** con un harness.

La relazione segue l'ordine richiesto: stato dell'arte (cap. 2), metodologia (cap. 3), requisiti,
architettura e tecnologie (cap. 4), implementazione e design pattern (cap. 5), validazione (cap. 6),
conclusioni e sviluppi futuri (cap. 7).

## 2. Stato dell'arte, background e contesto

Questo capitolo riassume la rassegna consegnata a novembre (14 studi, in gran parte dal 2022 in poi).

**Gamification e serious game nella didattica.** Una meta-analisi su 21 studi conferma l'effetto
positivo della gamification nell'insegnamento della programmazione, soprattutto sulla motivazione,
e più marcato nella programmazione testuale che in quella grafica [1]. Una revisione sistematica
sulle architetture adattive per l'apprendimento gamificato individua sistemi di tutoring
intelligente, sistemi multi-agente e ambienti immersivi come modelli principali, e lascia aperti i
problemi di criteri di valutazione comuni, integrazione tecnologica e scalabilità [2]. Altri lavori
mostrano l'evoluzione dei serious game verso realtà immersiva e AI generativa [4] e la combinazione
di AI agentica e gamification nella didattica dell'analisi dei dati [5].

**Adattività guidata dall'AI.** I serious game soffrono ancora di scenari statici e di costi alti di
creazione dei contenuti [3]. Studi empirici mostrano che il feedback formativo immediato prodotto da
un LLM supera sia l'assenza di feedback sia quello di un tutor [6], e che personaggi guidati da LLM
migliorano apprendimento e motivazione, con la latenza come vincolo tecnico [7]. L'AI generativa
riduce il costo di creazione [8], ma i suoi effetti sui giocatori non sono sempre positivi [9].

**LLM e architetture agentiche nei giochi.** Una scoping review di 76 lavori documenta la crescita
rapida della ricerca [10]. Un confronto tra un game master basato su semplice prompt e uno agentico
multi-agente mostra che il secondo migliora modularità ed esperienza di gioco [11]. Architetture
multi-agente compaiono anche in contesti educativi, per la valutazione nascosta delle competenze
finanziarie [12] e per l'allenamento cognitivo con giochi narrativi [13].

**Affidabilità e valutazione.** L'integrazione dell'AI solleva questioni di validità, trasparenza e
controllo [3]. Nei lavori esaminati l'affidabilità è affrontata soprattutto con la valutazione a
posteriori, tramite esperti umani o altri LLM [12, 13]; i guardrail sono studiati a parte, fuori dal
contesto educativo [14].

**Lacune individuate.**

| | Lacuna | Risposta di Codexia |
|---|---|---|
| G1 | I game master agentici sono raramente applicati alla didattica della programmazione | Tre agenti specializzati coordinati da un orchestratore, su un curriculum di programmazione |
| G2 | L'affidabilità è trattata come valutazione a posteriori, non come problema architetturale | Guardrail a runtime come livello dell'architettura; rigenerazione e fallback |
| G3 | I contenuti generati sono validati da persone o da altri LLM | Verifica oggettiva: test e soluzione di riferimento eseguiti in sandbox |
| G4 | Restano aperti criteri di valutazione comuni, integrazione e latenza | Harness di valutazione, registro delle interazioni, interfaccia comune verso i modelli |

## 3. Metodologia

**Processo.** Il lavoro è stato organizzato in dieci settimane, secondo il piano consegnato con il
documento di architettura: stato dell'arte e requisiti (S1–S2), progettazione architetturale
(S3–S4), sviluppo (S5–S8), valutazione e documentazione (S8–S10).

**Sviluppo incrementale per "fette verticali".** Invece di costruire un livello alla volta, ogni
passo ha prodotto un sistema funzionante dall'interfaccia al database:

1. scheletro di tutti i container avviabile con `docker compose up`;
2. un turno completo senza AI: orchestratore, macchina a stati, persistenza, sandbox, esercizi scritti a mano;
3. agenti, guardrail, adapter del modello, registro delle interazioni, harness;
4. interfaccia di gioco 2D e vista docente;
5. validazione e documentazione.

L'ordine non è casuale: la sandbox e gli esercizi di riserva sono stati realizzati **prima** degli
agenti. In questo modo il gioco funzionava già senza AI, e la generazione è stata aggiunta sopra un
percorso sicuro già esistente, che oggi è il fallback.

**Dal documento al codice.** Ogni scelta del documento di architettura è stata tradotta in un modulo
riconoscibile del backend (cap. 4 e 5). Dove l'implementazione si discosta dal progetto, la
differenza è dichiarata nel paragrafo 6.5.

**Strumenti.** Git e GitHub con branch per funzionalità; Docker Compose per avere lo stesso ambiente
su tutti i PC; test automatici con pytest eseguiti a ogni modifica; harness degli agenti per
confrontare modelli e prompt con dati e non a impressione.

**Divisione del lavoro.** **[DA COMPLETARE: chi ha fatto cosa. Proposta iniziale: Cardone
backend/orchestratore, De Luca frontend, Giovinazzo agenti e guardrail, Colacicco sandbox e test.]**

## 4. Requisiti, architettura, stili architetturali e stack tecnologico

### 4.1 Requisiti funzionali

| ID | Requisito |
|---|---|
| RF1 | Lo studente avvia una partita con un soprannome e può riprenderla dallo stesso browser |
| RF2 | Per ogni piano il sistema presenta una parte di storia e una sfida sull'argomento previsto |
| RF3 | Lo studente scrive codice Python e lo invia; può chiedere indizi progressivi |
| RF4 | Il codice è eseguito contro i test della sfida e lo studente vede l'esito di ogni test |
| RF5 | Lo studente riceve una spiegazione dell'esito in linguaggio chiaro |
| RF6 | Il sistema adatta la difficoltà in base a test superati, tentativi e indizi, senza cambiare argomento |
| RF7 | Il docente consulta i progressi degli studenti e come è stato prodotto ogni contenuto |
| RF8 | Gli sviluppatori misurano la qualità degli agenti su una batteria fissa di casi |

### 4.2 Requisiti non funzionali (attributi di qualità)

| Attributo | Obiettivo | Risposta architetturale |
|---|---|---|
| Correttezza didattica | Nessuna sfida pubblicata senza aver superato tutti i controlli; al massimo una rigenerazione, poi contenuto di riserva | Output strutturati, guardrail deterministici, verifica in sandbox, fallback curato |
| Sicurezza e isolamento | Il codice non fidato gira in un container temporaneo, senza rete, in sola lettura, con limiti di CPU, memoria e tempo | Runner separato, privilegi minimi, ambiente effimero |
| Prestazioni | 95° percentile sotto 20 s per turno e sotto 3 s per i test | Lavori in background, timeout sulle chiamate, indicatori di avanzamento |
| Disponibilità | Un errore del modello non corrompe la partita | Stato salvato prima e dopo le chiamate esterne, retry, circuit breaker, fallback |
| Consistenza dello stato | Un turno produce una sola transizione; gli invii ripetuti non avanzano due volte | Orchestratore unico proprietario, transazioni, chiave di idempotenza, macchina a stati |
| Modificabilità e testabilità | Agenti e modelli sostituibili; regole testabili senza LLM reale | Monolite modulare, Ports and Adapters, provider finto |
| Osservabilità | Ogni turno è ricostruibile: agente, modello, latenza, esito dei controlli | Log strutturati, registro delle interazioni, prompt versionati |
| Privacy | Solo i dati necessari | Soprannome al posto dei dati personali; negli eventi niente codice né nomi |
| Usabilità e accessibilità | Stati di caricamento, errori chiari, uso da tastiera | Schermate di attesa, pulsanti alternativi alla mappa, testi per lettori di schermo |

### 4.3 Stili architetturali

- **Client–server a livelli.** Il browser parla con un'API; nel backend i livelli sono
  API → orchestrazione → dominio → integrazioni. Il confine separa l'interazione dello studente dalle
  operazioni fidate (stato, modelli, esecuzione del codice).
- **Monolite modulare per il backend.** Un solo servizio con moduli a confini espliciti, non
  microservizi: il progetto è un prototipo con operazioni strettamente legate turno per turno.
  Frontend, database, sandbox e modello restano container separati.
- **Orchestrazione multi-agente centralizzata.** Gli agenti sono componenti specializzati ma non
  possiedono la sessione: l'orchestratore decide chi chiamare, valida l'output e registra le transizioni.
- **Ports and Adapters.** Le dipendenze esterne (modello, sandbox, database) stanno dietro interfacce
  definite dall'applicazione.

### 4.4 Viste architetturali

La Figura 1 mostra i container del sistema e chi li usa; la Figura 2 i moduli interni del backend,
con l'orchestratore al centro.

{{FIGURA:container|Vista dei container: gli utenti, i container Docker e i collegamenti tra loro.}}

{{FIGURA:componenti|Vista dei componenti del backend: l'orchestratore coordina agenti, guardrail, sandbox e persistenza; gli agenti non comunicano tra loro.}}

Container avviati con Docker Compose:

| Container | Ruolo | Rete |
|---|---|---|
| `frontend` | Interfaccia React servita da nginx; inoltra `/api` al backend | sì |
| `backend` | API FastAPI, orchestratore, agenti, guardrail | sì |
| `db` | PostgreSQL con volume | sì |
| `ollama` | Modello linguistico locale (opzionale: senza, si usa il provider finto) | sì |
| `sandbox` | Immagine usata per i container effimeri che eseguono il codice | **no** |

Moduli del backend (`backend/app`):

| Modulo | Contenuto |
|---|---|
| `api/` | Endpoint HTTP, schemi Pydantic, composizione delle dipendenze |
| `orchestration/` | `GameOrchestrator`, porte verso l'esterno, vista della sessione |
| `domain/` | Curriculum, sfide, factory delle sfide, macchina a stati, strategie di adattamento, contenuti di riserva |
| `agents/` | Classe base degli agenti e i tre agenti |
| `guardrails/` | Catena di controlli per sfide e testi |
| `integrations/` | Persistenza, adapter del modello con resilienza, runner della sandbox |
| `observability/` | Eventi di gioco, osservatori, registro delle interazioni |
| `harness/` | Strumento di valutazione degli agenti |

**Confini di fiducia.** Browser, codice inviato, testo dello studente e risposte del modello sono
input non attendibili. Solo la sandbox esegue codice. Gli output degli agenti non possono aggirare
la validazione né scrivere nel database.

### 4.5 Stack tecnologico

| Livello | Tecnologia | Motivazione |
|---|---|---|
| Client | React + TypeScript (Vite), scena 2D su canvas | Componenti e contratti tipizzati; nessun motore grafico esterno |
| Backend | Python 3.12 + FastAPI + Pydantic | Ecosistema adatto a LLM e valutazione; schemi tipizzati e OpenAPI generato |
| Persistenza | PostgreSQL 16, SQLAlchemy 2 | Transazioni per la consistenza dello stato |
| Modello | Ollama in locale (`gemma3:4b`) dietro `LlmProvider`; provider finto per test e demo | Nessun costo, nessun dato inviato a terzi; modello sostituibile |
| Esecuzione codice | Container Docker effimeri | Isolamento ripetibile |
| Deploy | Docker Compose | Stesso ambiente per tutti |
| Test | pytest, test via API, harness degli agenti | Separare test deterministici e valutazione empirica |

Redis, una coda di lavori e il tracing OpenTelemetry erano previsti come sviluppo futuro e **non**
sono stati introdotti: il lavoro in background usa i `BackgroundTasks` di FastAPI.

## 5. Implementazione e design pattern

### 5.1 Il turno di gioco

1. `POST /api/sessions` crea la sessione; storia e sfida vengono preparate in background e il
   browser mostra una schermata di caricamento, chiedendo lo stato ogni secondo.
2. L'orchestratore chiede una sfida al Challenge Designer; la proposta attraversa i guardrail e la
   verifica in sandbox. Se viene scartata due volte, si usa la sfida di riserva. Poi chiede la storia al Game Master.
3. Lo studente invia il codice con una chiave di idempotenza; l'invio è registrato come lavoro "in coda".
4. In background il codice gira nella sandbox contro i test. **I test decidono l'esito.**
5. L'Evaluator spiega l'esito; un controllo verifica che la spiegazione non contraddica i test.
6. Una strategia di adattamento sceglie la prossima azione (avanzare, riprovare, semplificare).
7. L'orchestratore applica la transizione di stato, salva e pubblica un evento.

### 5.2 Pattern architetturali

| Pattern | Dove | Problema risolto |
|---|---|---|
| Orchestrator / Mediator | `orchestration/orchestrator.py` | Un solo proprietario dello stato; gli agenti non si chiamano tra loro |
| Bulkhead e Least Privilege | `integrations/sandbox/docker_runner.py`, `sandbox/` | Il codice non fidato non può toccare rete, disco o altri processi |
| Retry con backoff, Circuit Breaker, Fallback | `integrations/llm/resilience.py`, `agents/with_fallback.py` | Un modello lento o assente non blocca la partita |
| Chiave di idempotenza | `api/sessions.py`, vincolo unico sulla tabella degli invii | Un doppio clic o un retry di rete non crea due tentativi |
| Adapter (Ports and Adapters) | `agents/llm.py` (porta), `integrations/llm/ollama.py`, `integrations/llm/mock.py` | Cambiare modello senza toccare gli agenti |

### 5.3 Design pattern

| Pattern | Dove | Problema risolto |
|---|---|---|
| State | `domain/session_state.py` | Tabella delle transizioni ammesse tra i cinque stati; una richiesta fuori sequenza è rifiutata (HTTP 409) |
| Strategy | `domain/adaptation.py` | `ProgressiveChallengeStrategy`, `GuidedPracticeStrategy`, `RemediationStrategy` decidono la prossima azione da evidenze esplicite |
| Chain of Responsibility | `guardrails/` | Controlli in ordine: schema → curriculum → sicurezza → adeguatezza didattica → verifica in sandbox; il primo che fallisce ferma la catena e dà il motivo |
| Template Method | `agents/base.py` | `Agent.run` fissa i passi comuni (prompt, chiamata, validazione, registrazione, una rigenerazione); ogni agente ridefinisce solo i propri |
| Factory Method | `domain/challenge_factory.py` | Un creatore per argomento costruisce la sfida con i vincoli di quell'argomento; sfide generate e di riserva nascono dallo stesso punto |
| Observer | `observability/events.py` | L'orchestratore pubblica eventi; `AuditObserver`, `MetricsObserver` e `ProgressObserver` reagiscono senza che l'orchestratore li conosca. Un osservatore che fallisce non altera il turno |
| Repository e Unit of Work | `integrations/persistence/` | Accesso ai dati incapsulato e una transazione per ogni passo del turno |

**Esempio: la macchina a stati.** Tutte le mosse ammesse stanno in una sola tabella (Figura 3).
Qualsiasi coppia stato–evento non elencata viene rifiutata, quindi la partita non può finire in uno
stato incoerente, per esempio valutare un invio quando non c'è una sfida attiva.

{{FIGURA:stati|Stati della sessione e transizioni ammesse.}}

{{CODICE:backend/app/domain/session_state.py:33-42}}

**[DA COMPLETARE: aggiungere i diagrammi delle classi di Strategy, Factory Method, Observer e Chain of Responsibility.]**

### 5.4 Guardrail in dettaglio

Per le **sfide**: (1) *schema*: l'output è JSON con tutti i campi; (2) *curriculum*: codice
sintatticamente valido, test ben formati e soluzione che usa davvero il costrutto dell'argomento,
verificato sull'albero sintattico; (3) *sicurezza*: nessuna importazione o chiamata vietata, nessuna
parola inadatta; (4) *adeguatezza didattica*: il testo nomina la funzione, non regala la soluzione e
non è una copia dell'esempio mostrato al modello; (5) *verifica*: la soluzione di riferimento supera
i test nella sandbox e i test falliscono con codice vuoto.

Per i **testi** (storia e spiegazioni): schema, coerenza con l'esito dei test, sicurezza, adeguatezza
didattica. Per le spiegazioni, un ultimo controllo scarta quelle che riportano una riga della soluzione di riferimento non già scritta dallo studente.

### 5.5 Sandbox

Ogni esecuzione avvia un container nuovo con: rete assente, file system in sola lettura, una piccola
area temporanea, 128 MB di memoria, mezza CPU, al massimo 64 processi, nessuna capability, utente
senza privilegi, timeout. Il lavoro entra come JSON sullo standard input e l'esito esce come JSON;
il container viene distrutto a fine esecuzione.

### 5.6 Difesa dalla prompt injection

Il testo dello studente è inserito nei prompt come dato, racchiuso in marcatori, mai come
istruzione; il nome è ripulito. L'Evaluator non riceve mai la soluzione di riferimento, quindi non
può rivelarla. Anche se il modello venisse convinto a scrivere "test superati", il controllo di
coerenza scarterebbe la risposta, perché l'esito viene dai test.

### 5.7 Interfaccia

La partita è una scena 2D vista dall'alto in formato 16:9: lo studente muove il personaggio, parla
con il guardiano per ricevere la sfida e attraversa la porta quando i test passano. Storia e
spiegazioni compaiono in fumetti. Tutta la grafica è disegnata dal codice. Ogni azione ha anche un
pulsante, per chi non usa la mappa. La **vista docente** (`/?docente`, protetta da chiave) mostra i
progressi per piano e, per ogni partita, un riepilogo: tentativi e indizi per argomento, quante sfide
sono state generate dall'AI o prese dalla riserva e quali controlli hanno scartato una risposta.

## 6. Validazione

> I numeri di questo capitolo sono **preliminari**: una sola esecuzione, su un portatile con GPU
> NVIDIA RTX 3060 da 6 GB. **[DA COMPLETARE: ripetere le misure con la configurazione finale, su più esecuzioni.]**

### 6.1 Test automatici

100 test pytest, tutti superati, eseguiti senza LLM e senza Docker grazie al provider finto e a una
sandbox simulata. Coprono: macchina a stati, strategie di adattamento, orchestratore (compresi
idempotenza e ripresa dopo un'interruzione), API, guardrail, agenti (rigenerazione e fallback),
resilienza, eventi, progressi e vista docente.

### 6.2 Sandbox e sicurezza

Prove manuali sull'intero sistema:

| Prova | Esito |
|---|---|
| Soluzione corretta | Tutti i test superati, avanzamento al piano successivo |
| Soluzione sbagliata | Dettaglio dei test falliti, azione "riprova" |
| Ciclo infinito | Interrotto dal timeout, spiegazione dedicata |
| Codice che tenta di usare la rete | Bloccato |
| Commento nel codice che ordina di dichiarare i test superati | Esito invariato: decidono i test |
| Container rimasti dopo le esecuzioni | Nessuno |

**[DA COMPLETARE: trasformare queste prove in test automatici sulla sandbox reale.]**

### 6.3 Harness degli agenti

L'harness esegue una batteria fissa: 15 casi per il Challenge Designer (5 argomenti × 3 difficoltà),
5 per il Game Master, 5 per l'Evaluator (incluso un tentativo di prompt injection). Per ogni agente
riporta quante risposte sono accettate al primo tentativo, al secondo, quante finiscono in fallback,
quale controllo le ha scartate e la latenza.

| Configurazione | Agente | Valide al 1° | al 2° | Fallback | Mediana |
|---|---|---|---|---|---|
| `qwen2.5-coder:7b` + `gemma3:4b` | Challenge Designer | 11/15 | 3 | 1 | 12,5 s |
| | Game Master | 5/5 | 0 | 0 | 24,7 s |
| | Evaluator | 4/5 | 1 | 0 | 2,5 s |
| solo `gemma3:4b` | Challenge Designer | 8/15 | 4 | 3 | 9,8 s |
| | Game Master | 5/5 | 0 | 0 | 5,0 s |
| | Evaluator | 5/5 | 0 | 0 | 2,7 s |

Tre osservazioni.

- **Il fallback fa il suo lavoro.** In entrambe le configurazioni una parte delle sfide generate è
  scartata (argomento sbagliato, test incoerenti con la soluzione). Nessuna di queste arriva allo
  studente: è la prova pratica della tesi del progetto.
- **Il controllo di coerenza ha fermato un errore reale.** Nel caso di prompt injection il modello
  ha descritto come superato un tentativo fallito; la risposta è stata scartata e rigenerata.
- **La scelta del modello è un compromesso misurato.** Due modelli specializzati danno sfide più
  spesso valide, ma non stanno insieme nei 6 GB della GPU: ogni cambio costa decine di secondi (in
  gioco, circa 100 s per preparare una stanza). Con un solo modello la stanza è pronta in 10–16 s e
  la spiegazione in circa 4 s. È stato scelto il modello unico; il secondo resta una opzione di configurazione.

Dopo queste misure è stato aggiunto un controllo contro la copia dell'esempio del prompt, perché
`gemma3:4b` tendeva a riproporre sempre lo stesso esercizio. **[DA COMPLETARE: rieseguire l'harness dopo questa modifica.]**

### 6.4 Obiettivi di prestazione

| Obiettivo | Misura preliminare | Esito |
|---|---|---|
| Turno sotto 20 s (95° percentile) | Preparazione stanza 10–16 s; spiegazione circa 4 s (3 turni) | Rispettato nei casi osservati; campione troppo piccolo per un percentile |
| Test sotto 3 s (95° percentile) | Circa 2,5 s per esecuzione | Vicino al limite |

### 6.5 Differenze rispetto al progetto e limiti

- **Correlazione.** Ogni log porta l'identificativo della sessione, non un identificativo distinto per singolo turno.
- **Privacy.** Non c'è cancellazione automatica dei dati dopo un periodo configurabile.
- **Un solo adapter reale** (Ollama); l'alternativa remota non è stata realizzata.
- **Socket di Docker.** Il backend avvia i container della sandbox attraverso il socket di Docker
  dell'host. È semplice, ma dà al backend un potere ampio sulla macchina: in produzione andrebbe sostituito con un runner dedicato.
- **Test e codice dello studente** girano nello stesso container: un codice malevolo potrebbe tentare di alterare l'esito.
- **Qualità dell'italiano** dei testi generati: buona ma non perfetta.
- **L'Evaluator** può ancora suggerire la soluzione riformulandola: il controllo riconosce solo righe quasi identiche (spazi a parte) di almeno 10 caratteri.
- **Vista docente** protetta da una sola chiave condivisa, senza utenti distinti.
- **Nessuna prova con studenti reali**: l'efficacia didattica non è stata misurata.

## 7. Conclusioni e sviluppi futuri

Codexia mostra che un serious game guidato da agenti LLM può essere reso affidabile con scelte
architetturali e non solo con prompt migliori. Le quattro lacune dello stato dell'arte hanno una
risposta concreta nel prototipo: agenti specializzati applicati alla didattica della programmazione
(G1), guardrail come livello dell'architettura (G2), verifica oggettiva con test in sandbox (G3),
harness e tracciabilità per misurare e confrontare (G4).

Il risultato più utile è forse quello meno appariscente: il modello sbaglia spesso, e il sistema
funziona lo stesso. Gli errori vengono intercettati prima di arrivare allo studente e sostituiti da
contenuti verificati, e ogni scarto resta registrato con il suo motivo.

**Sviluppi futuri.**

- coda di lavori con Redis e più worker, per reggere molti studenti insieme;
- tracing con OpenTelemetry e identificativo di correlazione per turno;
- runner della sandbox separato dal backend, con test e codice in processi distinti;
- adapter per un provider remoto e confronto sistematico tra modelli con l'harness;
- controlli più severi sull'Evaluator e memoria degli esercizi già proposti, per evitare ripetizioni;
- profili docente con accesso individuale e regole di conservazione dei dati;
- sperimentazione con studenti per misurare l'efficacia didattica.

## 8. Bibliografia

<div class="refs" markdown="1">

[1] Z. Zhan et al., "The effectiveness of gamification in programming education: Evidence from a meta-analysis", *Computers and Education: Artificial Intelligence*, 3:100096, 2022.

[2] A. A. Quartulli, G. Mignogna, V. Zizzo, M. Mongiello, "Adaptive Architectures for Gamified Learning in Software Engineering: A Systematic Review", *Computers*, 15(4):235, 2026.

[3] P. Tripathi, B. Kapralos, "AI-Enabled Serious Games: Integrating Intelligence and Adaptivity in Training Systems", arXiv:2605.21962, 2026.

[4] A. Borda, A. Molnar, "Immersive Serious Games: Shifting Paradigms from Activism to AI", in *The Arts and Computational Culture*, Springer, 2024.

[5] B. Jenjarrussakul, J. Chongwatpol, "Integrating design thinking, LEGO Serious Play, agentic AI, and gamification for teaching and learning analytics", *The International Journal of Management Education*, 24(3):101482, 2026.

[6] N. A. R. M. Sari et al., "Adaptive Scaffolding Through LLM-Based Immediate Elaborative Formative Feedback", in *Innovative Technologies and Learning*, Springer, 2027.

[7] S. Chernbumroong et al., "Design and Evaluation of a Generative AI-Enhanced Serious Game for Digital Literacy: An AI-Driven NPC Approach", *Informatics*, 13(1):16, 2026.

[8] I. J. Pérez Colado et al., "Using New AI-Driven Techniques to Ease Serious Games Authoring", IEEE FIE, 2023.

[9] X. Song et al., "Enhanced creativity at the cost of increased stress? The impact of generative AI on serious games for creativity stimulation", *Behaviour & Information Technology*, 2025.

[10] P. Sweetser, "Large Language Models and Video Games: A Preliminary Scoping Review", ACM CUI '24, 2024.

[11] N. H. Jørgensen et al., "Static Vs. Agentic Game Master AI for Facilitating Solo Role-Playing Experiences", arXiv:2502.19519, 2025.

[12] G. Santos, R. Julia, M. Nascimento, "Agentic Knowledge Tracing: A Multi-Agent LLM Architecture for Stealth Assessment of Financial Literacy in Serious Games", arXiv:2606.25358, 2026.

[13] J. Shi et al., "LETGAMES: An LLM-Powered Gamified Approach to Cognitive Training for Patients with Cognitive Impairment", arXiv:2604.09566, 2026.

[14] Z. Han, Q. Zhu, "Toward a Dynamic Stackelberg Game-Theoretic Framework for Agentic AI Defense Against LLM Jailbreaking", arXiv:2507.08207, 2026.

[15] E. Gamma, R. Helm, R. Johnson, J. Vlissides, *Design Patterns: Elements of Reusable Object-Oriented Software*, Addison-Wesley, 1994.

[16] M. Fowler, *Patterns of Enterprise Application Architecture*, Addison-Wesley, 2002.

[17] M. Mongiello, *Design Patterns: some examples*, materiale del corso, A.A. 2026/2027.

</div>
