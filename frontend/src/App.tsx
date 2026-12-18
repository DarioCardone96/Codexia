import { useEffect, useState } from "react";

type Health = {
  status: "ok" | "degraded";
  database: "up" | "down";
  llm_provider: string;
};

export default function App() {
  const [health, setHealth] = useState<Health | null>(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    fetch("/api/health")
      .then((response) => {
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        return response.json();
      })
      .then(setHealth)
      .catch(() => setError(true));
  }, []);

  return (
    <main>
      <h1>Codexia</h1>
      <p>La Torre degli Algoritmi: impara a programmare, una stanza alla volta.</p>

      <section aria-live="polite">
        <h2>Stato del sistema</h2>
        {error && <p className="bad">Il backend non risponde.</p>}
        {!error && !health && <p>Controllo in corso…</p>}
        {health && (
          <ul>
            <li>
              Backend: <strong className={health.status === "ok" ? "good" : "bad"}>{health.status}</strong>
            </li>
            <li>
              Database: <strong className={health.database === "up" ? "good" : "bad"}>{health.database}</strong>
            </li>
            <li>
              Provider LLM: <strong>{health.llm_provider}</strong>
            </li>
          </ul>
        )}
      </section>
    </main>
  );
}
