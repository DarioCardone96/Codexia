import { FormEvent, useEffect, useState } from "react";
import { ApiError, Session, api } from "./api";
import Game from "./Game";
import Teacher from "./Teacher";
import HeroPicker, { guessLook, loadLook, saveLook } from "./HeroPicker";
import { HeroLook } from "./TowerRoom";

const SAVED_SESSION_KEY = "codexia.sessionId";

export default function App() {
  const [session, setSession] = useState<Session | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [name, setName] = useState("");
  const [look, setLook] = useState<HeroLook>(loadLook);
  const [lookChosen, setLookChosen] = useState(false); // true once the player picked the hero by hand

  // On load, resume the game saved in this browser, if any.
  useEffect(() => {
    // A link like /?session=<id> opens that game directly (handy to continue on another browser).
    const savedId = new URLSearchParams(window.location.search).get("session") ?? localStorage.getItem(SAVED_SESSION_KEY);
    if (!savedId) {
      setLoading(false);
      return;
    }
    api
      .getSession(savedId)
      .then(setSession)
      .catch((problem) => {
        if (problem instanceof ApiError && problem.status === 404) localStorage.removeItem(SAVED_SESSION_KEY);
        else setError("Il server non risponde. Controlla che Codexia sia avviato e ricarica la pagina.");
      })
      .finally(() => setLoading(false));
  }, []);

  async function start(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const created = await api.startSession(name.trim());
      localStorage.setItem(SAVED_SESSION_KEY, created.id);
      saveLook(look);
      setSession(created);
    } catch {
      setError("Non è stato possibile iniziare la partita. Riprova tra poco.");
    } finally {
      setLoading(false);
    }
  }

  function leave() {
    localStorage.removeItem(SAVED_SESSION_KEY);
    setSession(null);
    setName("");
    setLookChosen(false);
  }

  // The teacher view lives at /?docente and has nothing to do with a game in progress.
  if (new URLSearchParams(window.location.search).has("docente")) return <Teacher />;

  if (session) return <Game session={session} look={look} onChange={setSession} onLeave={leave} />;

  return (
    <main className="start">
      <h1>Codexia</h1>
      <p className="subtitle">La Torre degli Algoritmi</p>
      <p>
        Cinque piani, cinque argomenti di Python. A ogni piano una sfida di programmazione: scrivi il codice, i test
        decidono se la porta si apre.
      </p>
      <section className="start-guide" aria-labelledby="start-guide-title">
        <h2 id="start-guide-title">Come si gioca</h2>
        <ol>
          <li>Esplora la stanza e incontra il guardiano.</li>
          <li>Risolvi una sfida di Python per aprire la porta.</li>
          <li>Usa test e indizi per capire cosa migliorare.</li>
        </ol>
        <p className="start-controls">
          <strong>Comandi:</strong> frecce o WASD per muoverti; Spazio, Invio o E per interagire. Puoi usare anche i pulsanti nei dialoghi.
        </p>
      </section>
      {loading ? (
        <p role="status">Caricamento…</p>
      ) : (
        <form onSubmit={start}>
          <label htmlFor="name">Come ti chiami, viaggiatore?</label>
          <input
            id="name"
            value={name}
            onChange={(event) => {
              setName(event.target.value);
              // Until the player picks a hero by hand, suggest one from the name.
              if (!lookChosen && event.target.value.trim() !== "") setLook(guessLook(event.target.value));
            }}
            maxLength={40}
            placeholder="Il tuo soprannome"
            required
          />
          <HeroPicker
            value={look}
            onChange={(chosen) => {
              setLook(chosen);
              setLookChosen(true);
            }}
          />
          <button type="submit" disabled={name.trim() === ""}>
            Entra nella Torre
          </button>
        </form>
      )}
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      <p className="note">
        <a href="/?docente">Area docente</a>
      </p>
    </main>
  );
}
