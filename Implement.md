# Hell Strip Identifier — Codex Execution Runbook

## Where this runbook applies

Use this file only in the `hell-strip-planting` repository, and only for the active
milestone or checkpoint named in `Documentation.md`. Do not apply it to another
workspace or repository.

## Authority and sources of truth

1. Follow applicable `AGENTS.md` instructions first.
2. Use `Prompt.md` for product goals, constraints, non-goals, and final completion.
3. Use `Plan.md` for milestone order, checkpoints, acceptance criteria, the target
   layout, and human gates. `Plan.md` supersedes `github-issues-draft.md`.
4. Use the active GitHub issue only when it does not conflict with the live
   repository or the sources above. If it conflicts, follow the higher source and
   record the conflict. Do not implement the stale instruction.
5. Use `Documentation.md` for observed status, evidence, and accepted decisions.
   A proposed decision is not acceptance. An unverified status line is not proof.

When sources conflict, stop and record the conflict. Do not silently choose a
scope-changing interpretation.

## Start of a work session

1. Read `AGENTS.md`, `Prompt.md`, `Plan.md`, `Implement.md`, and the current entries
   in `Documentation.md`.
2. Inspect the working tree and preserve unrelated user changes.
3. Identify exactly one active milestone, or one checkpoint when the milestone has
   checkpoints.
4. Confirm prerequisite milestones, earlier checkpoints, and human gates are
   accepted. Pending decisions in `Documentation.md` are not accepted.
5. Create or use an isolated worktree for substantive implementation.
6. Write a short implementation plan before editing.

If no milestone or checkpoint is clearly authorized, stop and ask for direction.
Do not start Milestone 0 because it is merely the next planned item.

## Implementation loop

For each small slice of the active checkpoint:

1. Inspect the relevant live code and tests.
2. Make the smallest coherent change that advances an acceptance criterion.
3. Add or update deterministic tests with behavioral changes.
4. Run the narrowest useful checks for fast feedback.
5. Inspect failures and repair causes introduced by the work.
6. Inspect the diff for scope creep, generated files, secrets, and accidental large
   artifacts.
7. Record verified progress and decisions in `Documentation.md`.
8. Repeat until that checkpoint's acceptance criteria are satisfied.

Stop at the checkpoint boundary. Do not start the next checkpoint or milestone in
the same session unless the human explicitly allows that overlap.

If required validation fails, repair it before reporting the checkpoint ready. Do
not move on while it is failing.

## Required validation

Before reporting any milestone or checkpoint ready for review, run the commands
required by `AGENTS.md`:

```bash
uv run ruff check .
uv run ruff format --check .
uv run pytest
```

Run `uv sync --locked` when the environment is not synchronized. Also run any
checkpoint-specific commands in `Plan.md`, including frontend lint, tests, type
checks, and builds once those commands exist and are recorded in `Documentation.md`.

Report exact commands and outcomes. Never describe a check as passing if it was not
run, was blocked, or collected no relevant tests.

## How to ask for a decision

When a human gate is not accepted, stop implementation of the blocked checkpoint and
add a pending decision to `Documentation.md` with:

- decision id and the checkpoint it blocks;
- the smallest question;
- two or three options;
- a recommendation and why;
- what acceptance unblocks;
- what it costs or risks.

Do not pick the option in code while it is pending. Do not re-ask a decision that is
already accepted.

## Scope and safety rules

- Do not add production dependencies without an accepted decision.
- FastAPI and Uvicorn are the only production dependencies approved for Milestone
  0. Add them through uv; another production dependency requires a separate
  accepted decision.
- Do not create `frontend/` before the toolchain decision is accepted.
- Do not edit `.env*`, credentials, or secrets.
- Git and GitHub writes require explicit human authorization or the standing
  authorization in the accepted checkpoint handoff below. Deployments, releases,
  and other external writes require separate authorization.
- Do not enable, dispatch, or otherwise run the agentic workflows in
  `.github/workflows/`. They stay paused. An `agent-ready` label is not permission.
- Do not download imagery unless the active checkpoint is a live smoke checkpoint
  and the pilot box is accepted.
- Enforce the search-area cap in `Prompt.md` before any imagery download.
- Do not commit rasters, GeoTIFF fixtures, caches, credentials, or generated build
  artifacts. Deterministic fixtures are recorded JSON and synthetic in-memory
  arrays. A committed sample image requires prior acceptance and must be at most
  1 MB.
- Do not replace the uv project with a second Python dependency system.
- Do not add `requirements.txt`, `backend/`, `ml/`, `infra/`, or Docker Compose as a
  parallel structure.
- The baseline detector is raster-only. Do not add OpenStreetMap or another vector
  road, sidewalk, or parcel source.
- Do not hardcode invasive species or ranking weights. Use only accepted sources
  and accepted weights.
- Do not expand a baseline checkpoint into a custom model or production deployment.
- Preserve replaceable boundaries for imagery and plant-data providers.
- Ask before decisions that materially change product behavior, architecture,
  ranking policy, model choice, data licensing, or operating cost.

## Handling blockers and new information

- Exhaust safe, read-only investigation before declaring a blocker.
- Record the blocker, evidence, impact, and smallest decision needed in
  `Documentation.md`.
- If upstream data or APIs differ from assumptions, preserve a small redacted
  evidence snippet. Do not commit secrets or large payloads.
- If a GitHub issue is stale relative to `Plan.md` or the repository, record the
  reconciliation and follow `Plan.md`.
- Never mark a milestone or checkpoint complete because time or context is running
  low.

## Documentation protocol

Update `Documentation.md` after each meaningful checkpoint with:

- date and milestone or checkpoint;
- status change;
- files or components changed;
- validation commands and observed results;
- decisions and rationale, including whether they are proposed or accepted;
- blockers, risks, and follow-ups;
- the next concrete action.

Keep entries factual and concise. Correct earlier assumptions explicitly rather than
rewriting history invisibly.

## Review handoff

When a checkpoint is ready, stop for human review and report:

- acceptance criteria satisfied and any exceptions;
- concise implementation summary;
- changed files and diff scope;
- validation evidence;
- decisions and assumptions;
- known issues and follow-ups;
- the exact next checkpoint and whether a human gate still blocks it.

Do not begin a later checkpoint until the current one is accepted or the human
explicitly authorizes overlap.

## Accepted checkpoint handoff

Human acceptance of the reviewed checkpoint is the approval gate for its
repository handoff. The following actions are covered by that standing authorization,
without a separate prompt for each Git command:

1. Verify the current checkpoint branch and working tree. Record the acceptance
   in `Documentation.md` and update `Plan.md` status as appropriate. Include only
   the reviewed checkpoint changes and its acceptance documentation.
2. Run the required backend and frontend validation as applicable and inspect the
   staged diff. Commit the accepted changes with a descriptive message. Reuse an
   existing checkpoint commit when the reviewed changes have already been committed.
3. Push the checkpoint branch to the project's `origin` and open or update its
   pull request targeting `main` in `AartiNdi/hell_strip_planting`.
4. Check the pull request's head, target, mergeability, required checks and
   review requirements. Merge using an ordinary permitted GitHub merge method
   after the required checks pass. Do not bypass branch protection, force-push,
   or merge unrelated or unreviewed changes. If a conflict, failed required check,
   or new change outside the accepted scope prevents merging, report it and stop
   for review of that change.
5. Verify the merged PR and update the local `main` to the merged remote commit.
   Create and check out the next planned checkpoint branch from that commit
   using its milestone name. Preserve existing branches and commits.
6. Report the commit, pull request, merge result and checked-out branch. Stop
   before implementing the next checkpoint, which requires explicit authorization.

If the human requests a narrower handoff, follow that request. Use the local
Codex session and the existing Git/GitHub credentials; GitHub agentic workflows
remain paused. Do not enable workflows or change repository protections to
complete a handoff.
