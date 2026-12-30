import { KeyboardEvent, ReactNode, useCallback, useEffect, useRef, useState } from "react";
import { ApiError, Session, Submission, api } from "./api";
import SpeechBubble from "./SpeechBubble";
import TowerRoom, { HeroLook, RoomMode, SCENE_HEIGHT, SCENE_WIDTH, TILE, guardianTile } from "./TowerRoom";

type Props = {
  session: Session;
  look: HeroLook;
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

function toggleFullscreen() {
  if (document.fullscreenElement) void document.exitFullscreen();
  else void document.documentElement.requestFullscreen().catch(() => undefined);
}

export default function Game({ session, look, onChange, onLeave }: Props) {
  const [code, setCode] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [talkedTo, setTalkedTo] = useState<string | null>(null); // id of the challenge the guardian has explained
  const escapePressed = useRef(false);

  const { challenge, last_submission: submission, state } = session;
  // The room is shown only when the Game Master has finished: until then, a loading screen.
  const preparing = state === "AwaitingChallenge" || challenge === null;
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
  // Talking always moves the game on: it opens the challenge, retries after a failure,
  // or climbs to the next floor when the challenge is solved.
  function handleTalk() {
    if (state === "AwaitingSubmission" && challenge) setTalkedTo(challenge.id);
    else if (state === "ShowingFeedback" && !busy) goOn();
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

  const floorNumber = session.objective_index + 1;
  const roomName = session.rooms[session.objective_index];

  // ---- who is speaking, and what the room shows
  let mode: RoomMode = "guardian";
  let speech: { speaker: string; text: string; narration?: boolean; actions?: ReactNode } | null = null;

  if (!preparing && challenge) {
    if (evaluating) {
      mode = "thinking";
      speech = { speaker: "Guardiano", text: "Fermo lì. Metto alla prova il tuo codice…" };
    } else if (state === "ShowingFeedback" && submission) {
      mode = solved ? "open" : "guardian";
      speech = {
        speaker: "Guardiano",
        text: (submission.feedback ?? "") + (solved ? " La porta è aperta: puoi salire." : ""),
        actions: submission.next_action && (
          <button className="continue-action" disabled={busy} onClick={goOn}>
            {CONTINUE_LABEL[submission.next_action]}
          </button>
        ),
      };
    } else if (!panelOpen) {
      speech = {
        speaker: "Game Master",
        narration: true,
        text: challenge.narrative,
        actions: (
          <>
            <button onClick={() => setTalkedTo(challenge.id)}>Parla con il guardiano</button>
            <span className="note">oppure raggiungilo con le frecce e premi Spazio</span>
          </>
        ),
      };
    } else if (submission?.status === "failed") {
      speech = { speaker: "Guardiano", text: submission.feedback ?? "Qualcosa non ha funzionato. Riprova." };
    } else {
      speech = {
        speaker: "Guardiano",
        text: `Di qui non si passa senza superare la prova: «${challenge.title}». Scrivi il tuo codice nella pergamena e fammelo vedere.`,
      };
    }
  }

  // The balloon starts next to the guardian's head, wherever the guardian is standing.
  const guardian = guardianTile(mode);
  const balloonPosition = {
    left: `${(((guardian.x + 1) * TILE + 30) / SCENE_WIDTH) * 100}%`,
    top: `${((guardian.y * TILE - 70) / SCENE_HEIGHT) * 100}%`,
    right: panelOpen ? "41.5%" : "22%",
  };

  return (
    <div className="screen">
      <div className="stage">
        {preparing ? (
          <div className="loader" role="status">
            <p className="loader-floor">
              Piano {floorNumber} di {session.objectives_total}
            </p>
            <h2>{roomName}</h2>
            <div className="loader-steps" aria-hidden="true">
              <span />
              <span />
              <span />
              <span />
              <span />
            </div>
            <p>Il Game Master sta preparando la stanza e la sfida…</p>
          </div>
        ) : (
          <>
            <TowerRoom
              key={`${session.objective_index}-${challenge?.id}`}
              floor={session.objective_index}
              mode={mode}
              attention={mode === "guardian" && !panelOpen}
              onTalk={handleTalk}
              onEnterDoor={handleEnterDoor}
              look={look}
            />

            {speech && (
              <SpeechBubble
                speaker={speech.speaker}
                text={speech.text}
                variant={speech.narration ? "caption" : "speech"}
                style={speech.narration ? undefined : balloonPosition}
              >
                {speech.actions}
              </SpeechBubble>
            )}

            {challenge && panelOpen && (
              <section className="panel" aria-labelledby="challenge-title">
                <p className="topic">
                  {session.objective?.title} · difficoltà {challenge.difficulty} di 3 ·{" "}
                  {challenge.source === "generated" ? "sfida generata dall'AI e verificata" : "sfida di riserva"}
                </p>
                <h2 id="challenge-title">{challenge.title}</h2>
                <p>{withInlineCode(challenge.prompt)}</p>

                {challenge.hints_revealed.length > 0 && (
                  <ol className="hints" aria-label="Indizi">
                    {challenge.hints_revealed.map((hint) => (
                      <li key={hint}>{withInlineCode(hint)}</li>
                    ))}
                  </ol>
                )}

                <label htmlFor="editor">Il tuo codice (Python)</label>
                <textarea
                  id="editor"
                  value={code}
                  onChange={(event) => setCode(event.target.value)}
                  onKeyDown={handleEditorKey}
                  spellCheck={false}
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

                {submission && state === "ShowingFeedback" && submission.total_count > 0 && (
                  <div className={`result ${submission.passed ? "passed" : "failed"}`} aria-live="polite">
                    <div className="result-heading">
                      <span className="result-mark" aria-hidden="true">{submission.passed ? "✓" : "!"}</span>
                      <div>
                        <p className="result-status">{submission.passed ? "Sfida superata" : "C'è ancora da provare"}</p>
                        <h3>Test superati: {submission.passed_count} su {submission.total_count}</h3>
                      </div>
                    </div>
                    {submission.next_action && (
                      <p className="result-next">
                        <strong>Prossimo passo:</strong> {CONTINUE_LABEL[submission.next_action]}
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
                  </div>
                )}
              </section>
            )}
          </>
        )}

        <div className="hud">
          <ol className="tower" aria-label="Piani della Torre">
            {session.rooms.map((room, index) => (
              <li
                key={room}
                title={room}
                className={index < session.objective_index ? "done" : index === session.objective_index ? "current" : ""}
                aria-current={index === session.objective_index ? "step" : undefined}
              >
                {index + 1}
                <span className="sr-only"> {room}</span>
              </li>
            ))}
          </ol>
          <span className="hud-floor">
            Piano {floorNumber} di {session.objectives_total}
          </span>
          <span className="hud-room">
            {roomName} · {session.learner_name}
          </span>
          <button className="link" onClick={toggleFullscreen}>
            Schermo intero
          </button>
          <button className="link" onClick={onLeave}>
            Abbandona
          </button>
        </div>

        {error && (
          <p className="error toast" role="alert">
            {error}
          </p>
        )}
      </div>
    </div>
  );
}
