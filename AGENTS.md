# AGENTS.md

## Commands
- Sync env: `uv sync --locked`
- Run anything: `uv run <cmd>` (never bare python/pip)
- Tests: `uv run pytest`
- Lint: `uv run ruff check .`
- Format: `uv run ruff format --check .`
- Before finishing any task: run the lint + format + tests above and report results.

## Layout
- Source lives in `src/`.
- Tests live in `tests/` and should mirror the package structure. The directory may be absent until tests are added.
- Agentic workflow sources live in `.github/workflows/*.md`.
- Treat `.github/workflows/*.lock.yml` and `uv.lock` as generated; update them only through their respective tools.

## Rules
- Use type hints on public functions.
- Prefer small, focused changes.
- Do not add production dependencies without asking.
- Never edit `.env*` or commit secrets.
- Keep changes limited to the requested task.
- Do not over-engineer the code.
- Do not be overly defensive in coding.
- Add or update tests when changing behavior.
- Do not create issues or perform Git/GitHub writes unless explicitly requested or
  authorized by the accepted-checkpoint handoff below.

## Accepted checkpoint handoff
- Human acceptance of a reviewed checkpoint authorizes committing its approved
  changes, pushing the checkpoint branch, opening or updating its pull request
  to `main`, merging after required checks pass, and creating and checking out
  the next checkpoint branch from the merged `main`.
- Follow the handoff in `Implement.md`. Stop for conflicts, failed required checks,
  or changes outside the accepted scope. Never force-push or bypass protections.
- Starting implementation of the next checkpoint still requires explicit human
  authorization. GitHub agentic workflows remain paused.

## Validation
- If the environment is not synchronized, run `uv sync --locked`.
- Run:
  - `uv run ruff check .`
  - `uv run ruff format --check .`
  - `uv run pytest`
- These checks cover the whole repository, including top-level Python scripts.
- Report all results. If pytest collects no tests, report that explicitly.
