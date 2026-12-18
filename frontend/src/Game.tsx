import { KeyboardEvent, ReactNode, useCallback, useEffect, useRef, useState } from "react";
import { ApiError, Session, Submission, api } from "./api";
import DialogueBox from "./DialogueBox";
import TowerRoom, { RoomMode } from "./TowerRoom";

type Props = {
  session: Session;
  onChange: (session: Session) => void;
  onLeave: () => void;
};

const POLL_INTERVAL_MS = 1000;

const CONTINUE_LABEL: Record<NonNullable<Submission["next_action"]>, string> = {
  advance: "Attraversa la porta",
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
  const [talkedTo, setTalkedTo] = useState<string | null>(null); // id of the challenge the guardian has explained
  const escapePressed = useRef(false);

  const { challenge, last_submission: submission, state } = session;
  const evaluating = state === "EvaluationInProgress";
  const solved = state === "ShowingFeedback" && submission?.passed === true;
  // The challenge panel opens after talking to the guardian (or when a game in progress is resumed).
  const panelOpen = challenge !== null && (talkedTo === challenge.id || submission !== null);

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

  const act = useCallback(
    async (action: () => Promise<Session>) => {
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
    },
    [onChange, session.id],
  );

  const goOn = useCallback(() => act(() => api.continueSession(session.id)), [act, session.id]);

  // What the room reports: the player talked to the guardian, or walked through the open door.
  function handleTalk() {
    if (state === "AwaitingSubmission" && challenge) setTalkedTo(challenge.id);
    else if (state === "ShowingFeedback" && !solved && !busy) goOn();
  }
  function handleEnterDoor() {
    if (solved && !busy) goOn();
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

  // ---- what the room shows and who is speaking
  let mode: RoomMode = "guardian";
  let dialogue: { speaker: string; text: string; actions?: ReactNode };

  if (!challenge || state === "AwaitingChallenge") {
    mode = "preparing";
    dialogue = { speaker: "Game Master", text: "Un momento… sto preparando la prossima stanza della Torre." };
  } else if (evaluating) {
    mode = "thinking";
    dialogue = { speaker: "Guardiano", text: "Fermo lì. Metto alla prova il tuo codice…" };
  } else if (state === "ShowingFeedback" && submission) {
    mode = solved ? "open" : "guardian";
    dialogue = {
      speaker: "Guardiano",
      text: (submission.feedback ?? "") + (solved ? " La porta è aperta: puoi salire." : ""),
      actions: submission.next_action && (
        <button disabled={busy} onClick={goOn}>
          {CONTINUE_LABEL[submission.next_action]}
        </button>
      ),
    };
  } else if (!panelOpen) {
    dialogue = {
      speaker: "Game Master",
      text: challenge.narrative,
      actions: (
        <>
          <button onClick={() => setTalkedTo(challenge.id)}>Parla con il guardiano</button>
          <span className="note">oppure raggiungilo con le frecce e premi Spazio</span>
        </>
      ),
    };
  } else if (submission?.status === "failed") {
    dialogue = { speaker: "Guardiano", text: submission.feedback ?? "Qualcosa non ha funzionato. Riprova." };
  } else {
    dialogue = {
      speaker: "Guardiano",
      text: `Di qui non si passa senza superare la prova: «${challenge.title}». Scrivi il tuo codice qui sotto e fammelo vedere.`,
    };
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

      <div className="stage">
        <TowerRoom key={session.objective_index} floor={session.objective_index} mode={mode} onTalk={handleTalk} onEnterDoor={handleEnterDoor} />
        <DialogueBox speaker={dialogue.speaker} text={dialogue.text}>
          {dialogue.actions}
        </DialogueBox>
      </div>

      {challenge && panelOpen && (
        <div className="columns">
          <section aria-labelledby="challenge-title">
            <p className="topic">
              {session.objective?.title} · difficoltà {challenge.difficulty} di 3 ·{" "}
              {challenge.source === "generated" ? "sfida generata dall'AI e verificata" : "sfida di riserva"}
            </p>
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

            {submission && state === "ShowingFeedback" && submission.total_count > 0 && (
              <div className={`result ${submission.passed ? "passed" : "failed"}`} aria-live="polite">
                <h3>
                  Test superati: {submission.passed_count} su {submission.total_count}
                </h3>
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
              rows={12}
              readOnly={state !== "AwaitingSubmission"}
            />
            <p className="note">Tab inserisce quattro spazi. Premi Esc e poi Tab per uscire dall'editor.</p>

            {state === "AwaitingSubmission" && (
              <div className="actions">
                <button disabled={busy || code.trim() === ""} onClick={() => act(() => api.submitCode(session.id, code))}>
                  Mostra il codice al guardiano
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
            {evaluating && <p role="status">I test sono in esecuzione nella sandbox…</p>}
          </section>
        </div>
      )}
    </div>
  );
}
