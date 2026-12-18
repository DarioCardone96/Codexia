// Client of the backend API. The types mirror the schemas in backend/app/api/schemas.py.

export type SessionState =
  | "AwaitingChallenge"
  | "AwaitingSubmission"
  | "EvaluationInProgress"
  | "ShowingFeedback"
  | "Completed";

export type TestCase = { name: string; outcome: "passed" | "failed"; message: string };

export type Submission = {
  id: string;
  status: "queued" | "running" | "completed" | "failed";
  code: string;
  passed: boolean | null;
  passed_count: number;
  total_count: number;
  cases: TestCase[];
  feedback: string | null;
  next_action: "advance" | "retry" | "remediate" | null;
};

export type Challenge = {
  id: string;
  title: string;
  narrative: string;
  prompt: string;
  starter_code: string;
  difficulty: number;
  source: string;
  hints_total: number;
  hints_revealed: string[];
};

export type Session = {
  id: string;
  learner_name: string;
  state: SessionState;
  objective_index: number;
  objectives_total: number;
  attempts: number;
  objective: { id: string; title: string; room: string; description: string } | null;
  challenge: Challenge | null;
  last_submission: Submission | null;
  closing_narrative: string | null;
  rooms: string[];
};

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
  }
}

async function request(path: string, init: RequestInit = {}): Promise<Session> {
  const response = await fetch(`/api${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...init.headers },
  });
  if (!response.ok) {
    let detail = `Errore ${response.status}`;
    try {
      const body = await response.json();
      if (typeof body.detail === "string") detail = body.detail;
    } catch {
      // the error had no JSON body: keep the generic message
    }
    throw new ApiError(response.status, detail);
  }
  return response.json();
}

// A fresh key for every click on "run": if the same request is sent twice
// (double click, network retry) the backend accepts it only once.
function newIdempotencyKey(): string {
  return typeof crypto.randomUUID === "function"
    ? crypto.randomUUID()
    : `${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

export const api = {
  startSession: (learnerName: string) =>
    request("/sessions", { method: "POST", body: JSON.stringify({ learner_name: learnerName }) }),
  getSession: (id: string) => request(`/sessions/${id}`),
  requestHint: (id: string) => request(`/sessions/${id}/hints`, { method: "POST" }),
  submitCode: (id: string, code: string) =>
    request(`/sessions/${id}/submissions`, {
      method: "POST",
      headers: { "Idempotency-Key": newIdempotencyKey() },
      body: JSON.stringify({ code }),
    }),
  continueSession: (id: string) => request(`/sessions/${id}/continue`, { method: "POST" }),
};
