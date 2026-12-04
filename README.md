# Hell Strip Identifier

Hell Strip Identifier is a local-first application for finding likely narrow
planting strips from aerial imagery and recommending suitable native plants. The
current baseline provides the backend health endpoint; later behavior is defined
in `Prompt.md` and staged in `Plan.md`.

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

## Project structure

- `src/hell_strip_planting/`: backend application code.
- `tests/`: backend tests that mirror the Python package.
- `frontend/`: Vite, React, and MapLibre application when frontend work begins.
- `data/ground_truth/`: reviewed evaluation data when it becomes available.
- `Prompt.md`: product goals and constraints.
- `Plan.md`: milestones, checkpoints, and repository layout ownership.
- `Documentation.md`: current status, decisions, and validation evidence.

## Development workflow

See `Plan.md` for milestone scope and `Implement.md` for the local Codex workflow
and review process. GitHub agentic workflows remain paused.
