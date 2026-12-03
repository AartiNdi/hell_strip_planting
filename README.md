# Hell Strip Identifier

Hell Strip Identifier is a local-first application for finding likely narrow
planting strips from aerial imagery and recommending suitable native plants. The
current Milestone 0 baseline provides the backend health endpoint; later behavior
is defined in `Prompt.md` and staged in `Plan.md`.

## Requirements and setup

Install [uv](https://docs.astral.sh/uv/) and synchronize the locked Python
environment from the repository root:

```bash
uv sync --locked
```

Do not create `requirements.txt` or install project packages with bare `pip`.

## Run the health API

Start the local FastAPI application with Uvicorn:

```bash
uv run uvicorn hell_strip_planting.health:app --host 127.0.0.1 --port 8000
```

The project command starts the same application with those defaults:

```bash
uv run hell-strip-planting
```

In another terminal, check the endpoint:

```bash
curl http://127.0.0.1:8000/health
```

The response is HTTP 200 with:

```json
{"status":"ok"}
```

## Validation

Run the complete repository checks before requesting review:

```bash
uv run ruff check .
uv run ruff format --check .
uv run pytest
```

The health test uses FastAPI's in-process test client and does not open a network
connection.

## Repository layout and ownership

- `src/hell_strip_planting/health.py`: Milestone 0 health application.
- `src/hell_strip_planting/contracts.py`: Milestone 1 API contracts; create it only
  when that milestone is authorized.
- `src/hell_strip_planting/imagery/`: checkpoint 2a imagery code; create it only
  when authorized.
- `src/hell_strip_planting/detection/`: checkpoint 3a detection code; create it
  only when authorized.
- `src/hell_strip_planting/plants/`: checkpoint 4a recommendation code; create it
  only when authorized.
- `tests/`: tests that mirror the Python package. Later deterministic fixtures
  belong in `tests/fixtures/` after their checkpoint is authorized.
- `frontend/`: Vite, React, and MapLibre UI beginning at checkpoint 2b; it is not
  created during Milestone 0.
- `data/ground_truth/`: Milestone 6 reviewed evaluation data.

The existing uv project remains the repository root. Do not add parallel
`backend/`, `ml/`, or `infra/` trees, `requirements.txt`, or Docker Compose.

## Local Codex contribution workflow

GitHub issues are the backlog, but they do not authorize implementation. A human
selects one milestone or checkpoint, explicitly authorizes a local Codex task, and
reviews its diff and validation evidence before later work begins. Substantive work
uses an isolated local worktree and stops at the documented review boundary.

The agentic files under `.github/workflows/` stay paused. Do not enable or dispatch
them, and do not treat an `agent-ready` label as implementation authorization.
