import { FormEvent, useEffect, useState } from "react";
import { ApiError, Session, api } from "./api";
import Game from "./Game";

const SAVED_SESSION_KEY = "codexia.sessionId";

export default function App() {
  const [session, setSession] = useState<Session | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [name, setName] = useState("");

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
  }

  if (session) return <Game session={session} onChange={setSession} onLeave={leave} />;

  return (
    <main className="start">
      <h1>Codexia</h1>
      <p className="subtitle">La Torre degli Algoritmi</p>
      <p>
        Cinque piani, cinque argomenti di Python. A ogni piano una sfida di programmazione: scrivi il codice, i test
        decidono se la porta si apre.
      </p>
      {loading ? (
        <p role="status">Caricamento…</p>
      ) : (
        <form onSubmit={start}>
          <label htmlFor="name">Come ti chiami, viaggiatore?</label>
          <input
            id="name"
            value={name}
            onChange={(event) => setName(event.target.value)}
            maxLength={40}
            placeholder="Il tuo soprannome"
            autoFocus
            required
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
    </main>
  );
}
