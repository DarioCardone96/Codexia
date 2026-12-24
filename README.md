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

By default the backend uses a deterministic **mock** LLM provider, so no model and
no GPU are required: the whole pipeline (agents, guardrails, sandbox verification)
still runs. Stop everything with `docker compose down` (add `-v` to also delete the data).

### With a real local model (Ollama)

Create a `.env` file (see `.env.example`) containing `LLM_PROVIDER=ollama`, then:

```bash
# CPU only
docker compose --profile ollama up -d --build
# with an NVIDIA GPU
docker compose -f docker-compose.yml -f docker-compose.gpu.yml --profile ollama up -d --build
```

The first start downloads the model (`gemma3:4b`, about 3.3 GB) into a Docker volume.
Change it with `OLLAMA_MODEL` in `.env`. `OLLAMA_TEXT_MODEL` optionally gives the Game Master
and the Evaluator a different model from the Challenge Designer; it only pays off when both
models fit in the GPU memory together, otherwise every turn waits for a model swap.

### Teacher view

Open http://localhost:3000/?docente and enter the teacher key (`docente` by default, change it
with `TEACHER_KEY` in `.env`). It shows every learner's progress floor by floor and, for each
session, the timeline of game events and every exchange with the AI agents: model, latency,
which guardrail rejected an output and when a fallback was used.

## Tests and evaluation

```bash
# automated tests (no model, no database and no Docker needed inside them)
docker compose run --rm --no-deps backend pytest

# evaluation harness: runs the agents on a fixed set of cases and reports
# how often their output passes the guardrails, and how long the model takes
docker compose run --rm backend python -m app.harness
```

## Traceability

| URL | Content |
|-----|---------|
| `GET /api/sessions/{id}/audit` | every game event and agent interaction of a session, with the guardrail that rejected an output and when the fallback was used |
| `GET /api/metrics` | provider in use, circuit breaker state, counters, per-agent outcomes and latency |

## Repository layout

| Folder      | Content                                                        |
|-------------|----------------------------------------------------------------|
| `frontend/` | React + TypeScript client (Vite), served by nginx              |
| `backend/`  | FastAPI modular monolith: API, orchestration, domain, agents, guardrails, integrations |
| `sandbox/`  | Image of the isolated runner that executes the tests           |
