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

const AGENT_LABEL: Record<string, string> = {
  challenge_designer: "Esercizio",
  game_master: "Storia",
  evaluator: "Spiegazione",
};

const CHECK_LABEL: Record<string, string> = {
  schema: "formato",
  curriculum: "argomento",
  safety: "sicurezza",
  pedagogy: "adeguatezza didattica",
  verification: "la soluzione non supera i test",
  consistency: "coerenza con l'esito dei test",
};

function time(iso: string): string {
  return new Date(iso).toLocaleString("it-IT", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" });
}

/** Five marks, one per floor: solved, in progress, not started. */
function Floors({ objectives }: { objectives: ObjectiveProgress[] }) {
  return (
    <ol className="floors">
      {objectives.map((progress, index) => {
        const status = progress.solved ? "superato" : progress.challenges_seen > 0 ? "in corso" : "non iniziato";
        return (
          <li key={progress.objective_id} className={progress.solved ? "solved" : progress.challenges_seen > 0 ? "started" : ""} title={`${progress.title}: ${status}`}>
            {index + 1}
            <span className="sr-only">
              {" "}
              {progress.title}: {status}
            </span>
          </li>
        );
      })}
    </ol>
  );
}

function Detail({ detail }: { detail: LearnerDetail }) {
  const started = detail.objectives.filter((progress) => progress.challenges_seen > 0);
  const challenges = detail.events.filter((event) => event.type === "ChallengePublished");
  const generated = challenges.filter((event) => event.source === "generated").length;
  const rejected = detail.agent_interactions.filter((item) => item.outcome === "rejected");

  return (
    <div className="teacher-detail">
      <h3>Come sta andando</h3>
      {started.length === 0 ? (
        <p className="note">Nessuna attività registrata per questa partita.</p>
      ) : (
        <ul>
          {started.map((progress) => (
            <li key={progress.objective_id}>
              <strong>{progress.title}</strong>: {progress.solved ? "superato" : "in corso"} · {progress.attempts}{" "}
              {progress.attempts === 1 ? "tentativo" : "tentativi"} · {progress.hints_used}{" "}
              {progress.hints_used === 1 ? "indizio" : "indizi"}
            </li>
          ))}
        </ul>
      )}

      <h3>Cosa ha fatto l'AI</h3>
      <p>
        Sfide proposte: {challenges.length} ({generated} generate dall'AI e verificate, {challenges.length - generated} di
        riserva). Risposte dell'AI scartate dai controlli: {rejected.length}.
      </p>
      {rejected.length > 0 && (
        <ul>
          {rejected.map((item, index) => (
            <li key={index}>
              {AGENT_LABEL[item.role] ?? item.role}, controllo «{CHECK_LABEL[item.failed_check ?? ""] ?? item.failed_check}»
            </li>
          ))}
        </ul>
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
                <th>Cosa sta facendo</th>
                <th>Piani della torre</th>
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
                      <Floors objectives={learner.objectives} />
                    </td>
                    <td>{time(learner.updated_at)}</td>
                    <td>
                      <button className="link" aria-expanded={open?.session_id === learner.session_id} onClick={() => toggle(learner.session_id)}>
                        {open?.session_id === learner.session_id ? "Chiudi" : "Dettaglio"}
                      </button>
                    </td>
                  </tr>
                  {open?.session_id === learner.session_id && (
                    <tr className="detail-row">
                      <td colSpan={5}>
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
