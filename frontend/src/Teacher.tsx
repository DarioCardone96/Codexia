// Teacher view: who is playing, how far they got, and how each piece of content was produced.
// Read-only. It asks for the teacher key and sends it with every request.

import { FormEvent, Fragment, useCallback, useEffect, useState } from "react";
import { ApiError, LearnerDetail, LearnerSummary, ObjectiveProgress, teacherApi } from "./api";

const SAVED_KEY = "codexia.teacherKey";

const STATE_LABEL: Record<string, string> = {
  AwaitingChallenge: "stanza in preparazione",
  AwaitingSubmission: "sta risolvendo",
  EvaluationInProgress: "test in corso",
  ShowingFeedback: "legge la spiegazione",
  Completed: "torre completata",
};

const OUTCOME_LABEL: Record<string, string> = {
  accepted: "accettato",
  rejected: "scartato dai controlli",
  error: "errore del modello",
  fallback: "usato contenuto di riserva",
};

const EVENT_LABEL: Record<string, string> = {
  SessionStarted: "Partita iniziata",
  ChallengePublished: "Sfida pubblicata",
  HintRevealed: "Indizio richiesto",
  SubmissionReceived: "Codice inviato",
  AttemptEvaluated: "Tentativo valutato",
  EvaluationAbandoned: "Valutazione non riuscita",
  SessionCompleted: "Torre completata",
};

function time(iso: string): string {
  return new Date(iso).toLocaleString("it-IT", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" });
}

function ProgressCell({ progress }: { progress: ObjectiveProgress }) {
  const started = progress.challenges_seen > 0;
  const label = progress.solved ? "superato" : started ? "in corso" : "non iniziato";
  return (
    <td className={progress.solved ? "solved" : started ? "started" : "todo"}>
      <span aria-hidden="true">{progress.solved ? "✓" : started ? "…" : "–"}</span>
      <span className="sr-only">{label}</span>
      {started && (
        <small>
          tentativi: {progress.attempts} · indizi: {progress.hints_used}
        </small>
      )}
    </td>
  );
}

function describeEvent(event: LearnerDetail["events"][number]): string {
  if (event.type === "ChallengePublished") {
    return `argomento ${event.objective_id}, difficoltà ${event.difficulty}, ${event.source === "generated" ? "generata dall'AI" : "di riserva"}`;
  }
  if (event.type === "AttemptEvaluated") {
    return `${event.tests_passed}/${event.tests_total} test superati · prossima azione: ${event.next_action} · ${event.reason}`;
  }
  return "";
}

function Detail({ detail }: { detail: LearnerDetail }) {
  return (
    <div className="teacher-detail">
      <h3>Cronologia della partita</h3>
      <ol className="timeline">
        {detail.events.map((event, index) => (
          <li key={index}>
            <time>{time(event.at)}</time> <strong>{EVENT_LABEL[event.type] ?? event.type}</strong> {describeEvent(event)}
          </li>
        ))}
      </ol>

      <h3>Interazioni con gli agenti AI</h3>
      {detail.agent_interactions.length === 0 ? (
        <p className="note">Nessuna interazione registrata.</p>
      ) : (
        <table>
          <thead>
            <tr>
              <th>Ora</th>
              <th>Agente</th>
              <th>Modello</th>
              <th>Tentativo</th>
              <th>Esito</th>
              <th>Tempo</th>
              <th>Motivo dello scarto</th>
            </tr>
          </thead>
          <tbody>
            {detail.agent_interactions.map((item, index) => (
              <tr key={index} className={item.outcome}>
                <td>{time(item.at)}</td>
                <td>{item.role}</td>
                <td>{item.model}</td>
                <td>{item.attempt || "–"}</td>
                <td>{OUTCOME_LABEL[item.outcome] ?? item.outcome}</td>
                <td>{item.latency_ms ? `${(item.latency_ms / 1000).toFixed(1)} s` : "–"}</td>
                <td>{item.failed_check ? `[${item.failed_check}] ${item.reasons.join("; ")}` : ""}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}

export default function Teacher() {
  const [key, setKey] = useState(() => sessionStorage.getItem(SAVED_KEY) ?? "");
  const [typed, setTyped] = useState("");
  const [learners, setLearners] = useState<LearnerSummary[] | null>(null);
  const [open, setOpen] = useState<LearnerDetail | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async (teacherKey: string) => {
    setError(null);
    try {
      setLearners(await teacherApi.sessions(teacherKey));
      sessionStorage.setItem(SAVED_KEY, teacherKey);
      setKey(teacherKey);
    } catch (problem) {
      setLearners(null);
      if (problem instanceof ApiError && problem.status === 401) {
        sessionStorage.removeItem(SAVED_KEY);
        setKey("");
        setError("Chiave docente errata.");
      } else {
        setError("Il server non risponde. Riprova tra poco.");
      }
    }
  }, []);

  useEffect(() => {
    if (key) void load(key);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function toggle(sessionId: string) {
    if (open?.session_id === sessionId) {
      setOpen(null);
      return;
    }
    try {
      setOpen(await teacherApi.session(key, sessionId));
    } catch {
      setError("Non è stato possibile caricare il dettaglio.");
    }
  }

  function enter(event: FormEvent) {
    event.preventDefault();
    void load(typed);
  }

  if (!learners) {
    return (
      <main className="start">
        <h1>Area docente</h1>
        <p>Progressi degli studenti e tracciabilità dei contenuti generati dall'AI.</p>
        <form onSubmit={enter}>
          <label htmlFor="teacher-key">Chiave docente</label>
          <input id="teacher-key" type="password" value={typed} onChange={(event) => setTyped(event.target.value)} autoFocus required />
          <button type="submit">Entra</button>
        </form>
        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
        <p className="note">
          <a href="/">Torna al gioco</a>
        </p>
      </main>
    );
  }

  const rooms = learners[0]?.objectives ?? [];
  return (
    <main className="teacher">
      <header>
        <h1>Area docente</h1>
        <div className="actions">
          <button className="secondary" onClick={() => load(key)}>
            Aggiorna
          </button>
          <a href="/">Torna al gioco</a>
        </div>
      </header>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      {learners.length === 0 ? (
        <p>Nessuna partita ancora.</p>
      ) : (
        <div className="table-scroll">
          <table>
            <caption className="sr-only">Progressi degli studenti, una riga per partita</caption>
            <thead>
              <tr>
                <th>Studente</th>
                <th>Stato</th>
                <th>Piano</th>
                {rooms.map((room) => (
                  <th key={room.objective_id} title={room.room}>
                    {room.title}
                  </th>
                ))}
                <th>Ultima attività</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {learners.map((learner) => (
                <Fragment key={learner.session_id}>
                  <tr>
                    <th scope="row">{learner.learner_name}</th>
                    <td>{STATE_LABEL[learner.state] ?? learner.state}</td>
                    <td>
                      {learner.floor} di {learner.floors_total}
                    </td>
                    {learner.objectives.map((progress) => (
                      <ProgressCell key={progress.objective_id} progress={progress} />
                    ))}
                    <td>{time(learner.updated_at)}</td>
                    <td>
                      <button className="link" aria-expanded={open?.session_id === learner.session_id} onClick={() => toggle(learner.session_id)}>
                        {open?.session_id === learner.session_id ? "Chiudi" : "Dettaglio"}
                      </button>
                    </td>
                  </tr>
                  {open?.session_id === learner.session_id && (
                    <tr className="detail-row">
                      <td colSpan={rooms.length + 5}>
                        <Detail detail={open} />
                      </td>
                    </tr>
                  )}
                </Fragment>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </main>
  );
}
