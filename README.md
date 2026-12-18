# Codexia

Codexia is a web-based serious game for learning to program. The learner reads a
piece of story, solves a coding exercise and receives an explanation of the result.
Story, exercises and explanations are produced by three AI agents, driven by an
**agentic game master** architecture whose main goal is **reliability**.

Project for the course *Software Architecture and Pattern Design* (A.Y. 2026/2027),
Politecnico di Bari, DEI — Proposal 6, *Agentic Game Master for Adaptive Serious Games*.

**Gruppo Extra:** Dario Cardone, Gabriele De Luca, Angelo Giovinazzo, Tomas Colacicco.

## How it works

- **Game Master** tells the story, **Challenge Designer** writes the exercise with its
  tests and a reference solution, **Evaluator** explains the test results.
- Agents only *propose*. A plain-code **orchestrator** is the only component that
  changes the game state, and agents never talk to each other.
- Every agent output goes through a **guardrail pipeline** before reaching the learner.
- Correctness is decided by **tests**, not by the AI: code runs in an isolated,
  network-less, short-lived **sandbox** container.

## Run it

Requirements: Docker Desktop (or Docker Engine with the Compose plugin).

```bash
docker compose up -d --build
```

| Service  | URL                          |
|----------|------------------------------|
| Game     | http://localhost:3000        |
| API docs | http://localhost:8000/docs   |

By default the backend uses a deterministic **mock** LLM provider, so no model is
required. To use a local model with Ollama, set `LLM_PROVIDER=ollama` in `.env`
(see `.env.example`) and start with `docker compose --profile ollama up -d --build`.

Stop everything with `docker compose down` (add `-v` to also delete the database).

## Tests

```bash
docker compose run --rm backend pytest
```

## Repository layout

| Folder      | Content                                                        |
|-------------|----------------------------------------------------------------|
| `frontend/` | React + TypeScript client (Vite), served by nginx              |
| `backend/`  | FastAPI modular monolith: API, orchestration, domain, integrations |
| `sandbox/`  | Image of the isolated runner that executes the tests           |
