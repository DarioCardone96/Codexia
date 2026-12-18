import { KeyboardEvent, ReactNode, useEffect, useRef, useState } from "react";
import { ApiError, Session, Submission, api } from "./api";

type Props = {
  session: Session;
  onChange: (session: Session) => void;
  onLeave: () => void;
};

const POLL_INTERVAL_MS = 1000;

const CONTINUE_LABEL: Record<NonNullable<Submission["next_action"]>, string> = {
  advance: "Sali al piano successivo",
  retry: "Riprova",
  remediate: "Prova una sfida più semplice",
};

/** Shows text written with `backticks` as inline code. */
function withInlineCode(text: string): ReactNode[] {
  return text.split("`").map((part, index) => (index % 2 === 1 ? <code key={index}>{part}</code> : part));
}

export default function Game({ session, onChange, onLeave }: Props) {
  const [code, setCode] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const escapePressed = useRef(false);

  const { challenge, last_submission: submission, state } = session;
  const evaluating = state === "EvaluationInProgress";

  // A new challenge resets the editor: to the code already written if there is some, else to the starter code.
  useEffect(() => {
    if (challenge) setCode(submission?.code ?? challenge.starter_code);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [challenge?.id]);

  // While the tests are running (or a challenge is being prepared), ask the server for news every second.
  useEffect(() => {
    if (state !== "EvaluationInProgress" && state !== "AwaitingChallenge") return;
    const timer = setInterval(() => {
      api
        .getSession(session.id)
        .then(onChange)
        .catch(() => setError("Connessione al server interrotta. Sto riprovando…"));
    }, POLL_INTERVAL_MS);
    return () => clearInterval(timer);
  }, [state, session.id, onChange]);

  async function act(action: () => Promise<Session>) {
    setBusy(true);
    setError(null);
    try {
      onChange(await action());
    } catch (problem) {
      if (problem instanceof ApiError && problem.status === 409) {
        // The game moved on in the meantime (for example in another tab): show the current situation.
        onChange(await api.getSession(session.id));
      } else {
        setError("Qualcosa è andato storto. Riprova tra poco.");
      }
    } finally {
      setBusy(false);
    }
  }

  // Tab writes four spaces, as in a code editor. Pressing Esc first lets Tab leave the editor (keyboard users).
  function handleEditorKey(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === "Escape") {
      escapePressed.current = true;
      return;
    }
    if (event.key === "Tab" && !event.shiftKey && !escapePressed.current) {
      event.preventDefault();
      const area = event.currentTarget;
      const { selectionStart, selectionEnd } = area;
      setCode(code.slice(0, selectionStart) + "    " + code.slice(selectionEnd));
      requestAnimationFrame(() => area.setSelectionRange(selectionStart + 4, selectionStart + 4));
    }
    escapePressed.current = false;
  }

  if (state === "Completed") {
    return (
      <main className="start">
        <h1>Hai conquistato la Torre!</h1>
        <p>{session.closing_narrative}</p>
        <button onClick={onLeave}>Nuova partita</button>
      </main>
    );
  }

  return (
    <div className="game">
      <header>
        <div>
          <strong>Codexia</strong> · {session.learner_name}
        </div>
        <ol className="tower" aria-label="Piani della Torre">
          {session.rooms.map((room, index) => (
            <li
              key={room}
              className={index < session.objective_index ? "done" : index === session.objective_index ? "current" : ""}
              aria-current={index === session.objective_index ? "step" : undefined}
            >
              <span className="floor">{index + 1}</span> {room}
            </li>
          ))}
        </ol>
        <button className="link" onClick={onLeave}>
          Abbandona la partita
        </button>
      </header>

      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}

      {!challenge ? (
        <p role="status">Il Game Master sta preparando la prossima sfida…</p>
      ) : (
        <div className="columns">
          <section aria-labelledby="challenge-title">
            <p className="topic">
              {session.objective?.title} · difficoltà {challenge.difficulty} di 3 ·{" "}
              {challenge.source === "generated" ? "sfida generata dall'AI e verificata" : "sfida di riserva"}
            </p>
            <p className="narrative">{challenge.narrative}</p>
            <h2 id="challenge-title">{challenge.title}</h2>
            <p>{withInlineCode(challenge.prompt)}</p>

            {challenge.hints_revealed.length > 0 && (
              <div className="hints">
                <h3>Indizi</h3>
                <ol>
                  {challenge.hints_revealed.map((hint) => (
                    <li key={hint}>{withInlineCode(hint)}</li>
                  ))}
                </ol>
              </div>
            )}
          </section>

          <section aria-label="Il tuo codice">
            <label htmlFor="editor">Il tuo codice (Python)</label>
            <textarea
              id="editor"
              value={code}
              onChange={(event) => setCode(event.target.value)}
              onKeyDown={handleEditorKey}
              spellCheck={false}
              rows={14}
              readOnly={state !== "AwaitingSubmission"}
            />
            <p className="note">Tab inserisce quattro spazi. Premi Esc e poi Tab per uscire dall'editor.</p>

            {state === "AwaitingSubmission" && (
              <div className="actions">
                <button disabled={busy || code.trim() === ""} onClick={() => act(() => api.submitCode(session.id, code))}>
                  Esegui i test
                </button>
                <button
                  className="secondary"
                  disabled={busy || challenge.hints_revealed.length >= challenge.hints_total}
                  onClick={() => act(() => api.requestHint(session.id))}
                >
                  Chiedi un indizio ({challenge.hints_revealed.length}/{challenge.hints_total})
                </button>
              </div>
            )}

            <div aria-live="polite">
              {evaluating && <p role="status">I test sono in esecuzione nella sandbox…</p>}

              {submission && !evaluating && (state === "ShowingFeedback" || submission.status === "failed") && (
                <div className={`result ${submission.passed ? "passed" : "failed"}`}>
                  <h3>
                    {submission.status === "failed"
                      ? "Esecuzione non riuscita"
                      : submission.passed
                        ? "Porta aperta!"
                        : "La porta resta chiusa"}
                  </h3>
                  {submission.total_count > 0 && (
                    <p>
                      Test superati: {submission.passed_count} su {submission.total_count}
                    </p>
                  )}
                  <ul className="cases">
                    {submission.cases.map((testCase) => (
                      <li key={testCase.name} className={testCase.outcome}>
                        <span aria-hidden="true">{testCase.outcome === "passed" ? "✓" : "✗"}</span>{" "}
                        <code>{testCase.name}</code>
                        <span className="sr-only">{testCase.outcome === "passed" ? " superato" : " non superato"}</span>
                        {testCase.message && <pre>{testCase.message}</pre>}
                      </li>
                    ))}
                  </ul>
                  {submission.feedback && <p className="feedback">{withInlineCode(submission.feedback)}</p>}
                </div>
              )}
            </div>

            {state === "ShowingFeedback" && submission?.next_action && (
              <div className="actions">
                <button disabled={busy} onClick={() => act(() => api.continueSession(session.id))}>
                  {CONTINUE_LABEL[submission.next_action]}
                </button>
              </div>
            )}
          </section>
        </div>
      )}
    </div>
  );
}
