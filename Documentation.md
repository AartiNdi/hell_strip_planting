# Hell Strip Identifier — Status and Audit Log

This file records observed progress, decisions, validation evidence, blockers, and
operating instructions. Update it continuously according to `Implement.md`.

Proposed decisions are not accepted. Do not implement from a proposal.

## Current status

**Active milestone:** 2 — NAIP imagery service; checkpoint 2a complete

**Overall state:** Checkpoint 2a accepted; later checkpoints not started

**Next action:** Explicitly authorize checkpoint 2b before starting the imagery UI.
Do not run a live imagery request before checkpoint 2c and pilot-box acceptance.

## Milestone status

| Milestone | Status | Evidence | Next step |
| --- | --- | --- | --- |
| 0 — Repository baseline | complete | Health API, setup docs, and one deterministic test; required validation passes |  |
| 1 — API contracts | complete | Typed contracts, checked OpenAPI examples, capped bounds validation, and deterministic tests; required validation passes |  |
| 2a — Imagery backend | complete | Human-accepted replaceable NAIP catalog and clipping service, safe metadata API, recorded STAC JSON and synthetic raster tests; required validation passes |  |
| 2b — Imagery UI | not started | P-002 accepted and checkpoint 2a complete | Explicitly authorize checkpoint 2b |
| 2c — Imagery live smoke | not started | No implementation evidence | Accept 2b and a pilot box |
| 3a — Detector backend | not started | No implementation evidence | Accept 2a |
| 3b — Detection UI | not started | No implementation evidence | Accept 3a and 2b |
| 3c — Pilot inspection | not started | No implementation evidence | Accept 3b and a pilot clip |
| 4a — Plant backend | not started | No implementation evidence | Accept plant source, weights, and invasive source |
| 4b — Recommendation UI | not started | No implementation evidence | Accept 4a |
| 4c — Plant live smoke | not started | No implementation evidence | Accept 4b |
| 5 — UX hardening | not started | No implementation evidence | Complete 2b, 3b, and 4b |
| 6 — Ground truth | not started | No implementation evidence | Approve pilot blocks and provenance |
| 7 — Integrated review | not started | No implementation evidence | Complete preceding milestones |

Checkpoint 3a may follow accepted checkpoint 2a before the imagery UI exists.
Checkpoint 4a may follow Milestone 1 once its own gates are accepted. Do not skip
the review stop between checkpoints.

## Current repository snapshot

Observed when this harness was created:

- Python project management uses uv with `pyproject.toml` and `uv.lock`.
- Python package source is under `src/hell_strip_planting/`.
- The package currently exposes only a placeholder `main()` function.
- `github-issues-draft.md` describes seven intended implementation issues.
- Agentic GitHub workflow source and generated lock files exist under
  `.github/workflows/`.

This snapshot is historical evidence, not a permanent constraint. Future entries
must record changes to it.

## Decisions

### D-001 — Preserve uv as the Python dependency system

**Status:** accepted as repository constraint  
**Rationale:** The live repository and `AGENTS.md` already use uv. Introducing
`requirements.txt` would create conflicting dependency sources.  
**Consequence:** Add Python dependencies through uv and review generated lockfile
changes. Do not add `requirements.txt`.

### D-002 — Use milestone-gated local Codex work

**Status:** accepted as operating model  
**Rationale:** Local tasks can use the signed-in Codex environment, isolate changes
in worktrees, and stop for human diff review without an API-backed GitHub Actions
agent.  
**Consequence:** GitHub issues remain the backlog. A human authorizes each local
implementation task and external write. `Plan.md` supersedes issue-draft order and
layout.

### D-003 — Begin with explainable baselines

**Status:** provisional pending milestone review  
**Rationale:** A heuristic detector and explicit plant ranking can be measured and
replaced later without committing prematurely to a model architecture.  
**Consequence:** Advanced ML is out of scope until baseline evidence justifies it.

### D-004 — Build backend and frontend as vertical slices

**Status:** accepted as delivery strategy  
**Rationale:** Each new backend capability should be observable through the user
interface so integration errors and usability problems surface before later
milestones depend on it.  
**Consequence:** Milestones 2–4 are split into backend, UI, and live-smoke
checkpoints. Each checkpoint stops for review. Milestone 5 hardens the UI slices
instead of creating the frontend.

### D-005 — Target layout

**Status:** accepted

**Decision:** Use the tree in `Plan.md`. Milestone 0 documents it and adds only the
health check and tests. It does not create `frontend/`, `backend/`, `ml/`, `infra/`,
`requirements.txt`, or `docker-compose.yml`.  
**Consequence:** Milestone 0 may proceed with this layout. Later directories are
created only when their owning milestone and human gates are authorized.

### D-006 — Milestone 0 health check dependencies

**Status:** accepted

**Decision:** Use FastAPI for the application and Uvicorn as its local server.
Milestone 0 implements `GET /health` as a stable HTTP endpoint. Milestone 1 adds
the typed application contracts and OpenAPI examples to the same FastAPI app; do
not build a temporary standard-library server.

**Consequence:** FastAPI and Uvicorn are approved production dependencies for
Milestone 0 and must be added through uv with reviewed `pyproject.toml` and
`uv.lock` changes. No other production dependency is approved by this decision.
This resolves P-001 and unblocks Milestone 0.

### D-007 — Raster-only baseline detector

**Status:** proposed, pending human review  
**Proposal:** Milestone 3 uses only the clipped raster. It must not add
OpenStreetMap or another road, sidewalk, or parcel source. Image context between
impervious surfaces is a heuristic, not proof of a sidewalk-to-curb strip.  
**Unblocks:** Checkpoint 3a.

### D-008 — Search-area cap

**Status:** accepted

**Decision:** Reject a search before imagery access when the longer side exceeds
500 m or the area exceeds 0.25 km², measured in a documented projected CRS.

**Consequence:** Milestone 1 must define a stable client error for an invalid or
oversize box. Every later search must enforce the cap before imagery lookup,
signing, or download.

**Implemented measurement contract:** Milestone 1 projects EPSG:4326 source bounds
into a custom spherical equidistant cylindrical CRS centered on each box. Its
latitude of true scale is the box midpoint, its radius is 6,378,137 m, and its
normative PROJ form is recorded in each oversize response. This dependency-free
contract is the cap measurement used by later search implementations unless a new
accepted decision replaces it.

### D-009 — Candidate pilot box, not approved

**Status:** proposed candidate only; live calls are not approved  
**Place:** Woodloch town center, Montgomery County, Texas.  
**Source center:** 30.217963, -95.410255, from the Wikipedia coordinates for
Woodloch.  
**EPSG:4326 box:** west -95.412854, south 30.215717, east -95.407656, north
30.220209. This is about 500 m by 500 m around that center.  
**Caveat:** Woodloch is a three-street town of about 0.1 square miles. It may have
few sidewalk-to-curb strips. Under the accepted Milestone 1 cap projection, this
candidate measures about 500.012 m by 500.047 m (about 250,029 m²), so it is
slightly over the accepted cap and will be rejected. Shrink or replace it before
checkpoint 2c; it remains unapproved for live calls.
**Unblocks:** nothing until accepted.

### D-010 — GitHub agentic workflows stay paused

**Status:** accepted

**Decision:** Workflows under `.github/workflows/` remain disabled. Local Codex is
the only implementation path. Do not enable, dispatch, or feed them work through
`agent-ready`.  
**Consequence:** Milestone 0 documents the local Codex contribution path. An
`agent-ready` label is backlog metadata, not implementation authorization.

### D-011 — Deterministic fixture policy

**Status:** accepted
**Decision:** Tests use recorded JSON and synthetic in-memory arrays. Do not commit
GeoTIFF fixtures. Any later sample image needs its own acceptance and must be at
most 1 MB.  
**Unblocks:** Checkpoints 2a and 3a.

### D-012 — Checkpoint 2a production dependencies

**Status:** accepted
**Decision:** `pystac-client`, `planetary-computer`, `rasterio`, and `numpy` are
approved as production dependencies for checkpoint 2a. No other production
dependencies are approved.
**Consequence:** Checkpoint 2a may add these packages through uv and update
`pyproject.toml` and the generated `uv.lock`. Any additional production dependency
requires a separate accepted decision. This decision approves dependencies only;
starting checkpoint 2a still requires explicit human authorization.

## Accepted technology decisions

### P-002 — Frontend toolchain

**Status:** accepted

**Decision:** Use Vite, React, and MapLibre for the frontend beginning at checkpoint
2b.

**Consequence:** Checkpoint 2b may create `frontend/`, its package-manager lockfile,
and the dependencies required by this accepted stack after checkpoint 2a is
accepted. This decision does not authorize starting 2b early or substituting a
different framework or map library.

## Pending decisions

These are not accepted. The recommendation is input for review, not permission.

### P-003 — Plant-data source

**Blocks:** checkpoint 4a.  
**Options:**

1. rootfast only.
2. A USDA PLANTS-derived public source only.
3. rootfast first, with an approved fallback if a required field is missing.

**Recommendation:** do not choose until one read-only sample query is compared for
Texas county, native status, height, and light. No sample has been recorded yet.  
**Cost:** checkpoint 4a stays blocked.

### P-004 — Ranking weights

**Blocks:** checkpoint 4a. Do not implement this table while it is provisional.

| Rule | Proposed value | Role |
| --- | --- | --- |
| Native status | required | Omit the plant when unknown |
| Invasive status | exclude | Omit when listed or unknown |
| Mature height | weight 0.30 | Prefer height at or below 1 m |
| Full sun | weight 0.25 | Prefer full sun |
| Drought tolerance | weight 0.25 | Prefer drought tolerant |
| Compact form | weight 0.10 | Prefer a narrow habit |
| Pollinator value | weight 0.10 | Prefer documented pollinator value |

**Recommendation:** accept this table only after P-003 shows the source actually
contains these fields.  
**Cost:** none until checkpoint 4a.

### P-005 — Invasive-species source

**Blocks:** checkpoint 4a. Do not hardcode a private list.  
**Options:**

1. Texas Invasives plant list.
2. USDA PLANTS Texas noxious-weed list.
3. Both, with exclusion if either source lists the plant.

**Recommendation:** option 3, fail closed when neither source can be checked.  
**Cost:** one more lookup per recommendation, behind the plant client.

### P-006 — Pilot box confirmation

**Blocks:** checkpoints 2c, 3c, and 4c.  
**Options:**

1. Accept the Woodloch box in D-009.
2. Replace it with a sidewalk-rich block in Montgomery County or another Texas city.
3. Defer the choice until checkpoint 2a is in review.

**Recommendation:** option 3. D-009 is a concrete default, but Woodloch may be a
poor hell-strip example.  
**Cost:** no live imagery until the box is accepted.

## Validation history

### 2026-12-03 — Milestone 0

| Command | Result | Evidence |
| --- | --- | --- |
| `uv sync --locked` | passed | Resolved 31 packages; checked 29 packages |
| `uv run ruff check .` | passed | All checks passed |
| `uv run ruff format --check .` | passed | 14 files already formatted |
| `uv run pytest` | passed | 1 test passed |
| `uv run mypy src` | passed | No issues found in 2 source files |
| `uv run uvicorn hell_strip_planting.health:app --host 127.0.0.1 --port 8765` plus `curl http://127.0.0.1:8765/health` | passed | HTTP 200 with `{"status":"ok"}` |

Follow-up: human review of the Milestone 0 diff. Milestone 1 is not authorized.

### 2026-12-03 — Milestone 1

| Command | Result | Evidence |
| --- | --- | --- |
| `uv sync --locked` | passed | Resolved 31 packages; checked 29 packages |
| `uv run ruff check .` | passed | All checks passed |
| `uv run ruff format --check .` | passed | 16 files already formatted |
| `uv run pytest` | passed | 16 tests passed |
| `uv run mypy src` | passed | No issues found in 3 source files |
| In-process health, search, oversize, plant, and OpenAPI exercise | passed | Health 200; valid contract stubs 501; oversize search 422 with `search_area_too_large`; OpenAPI 3.1.0 exposes 3 paths and 13 schemas |

Outcome: Milestone 1 was accepted and checkpoint 2a was subsequently authorized.

### 2026-12-06 — Checkpoint 2a

| Command | Result | Evidence |
| --- | --- | --- |
| `uv sync --locked` | passed | Resolved 70 packages; checked 68 packages |
| `uv run ruff check .` | passed | All checks passed |
| `uv run ruff format --check .` | passed | 21 files already formatted |
| `uv run pytest tests/test_imagery.py -v` | passed | 16 imagery tests passed without network access |
| `uv run pytest` | passed with one upstream warning | 32 tests passed; `planetary-computer` emitted a Pydantic deprecation warning |
| `uv run mypy src tests` | passed | No issues found in 10 source files |

Outcome: checkpoint 2a was accepted on 2026-12-07. Checkpoint 2b is not authorized.

Use this format for future validation entries:

```text
Date:
Milestone or checkpoint:
Command:
Result:
Relevant output or failure:
Follow-up:
```

## How to run

Current repository commands:

```bash
uv sync --locked
uv run uvicorn hell_strip_planting.health:app --host 127.0.0.1 --port 8000
# Or use the project command with the same host and port defaults:
uv run hell-strip-planting
curl http://127.0.0.1:8000/health
curl http://127.0.0.1:8000/openapi.json
uv run ruff check .
uv run ruff format --check .
uv run pytest tests/test_imagery.py
uv run pytest
```

Live imagery, frontend, live-data, and evaluation commands must be added only after
they exist and have been verified.

## Demonstration checklist

The integrated demonstration is not available yet. When implemented, verify:

- local services start using documented commands;
- health check succeeds;
- an accepted pilot area inside the search-area cap can be selected;
- oversize areas fail before imagery download;
- imagery search and clipping stay bounded;
- signed imagery URLs are not visible in the frontend;
- candidate polygons render in the map;
- selected polygon details include area, estimated width, and confidence;
- selecting a polygon returns native plants from the accepted source and weights;
- unknown invasive status omits the plant;
- failures produce understandable messages;
- validation passes and limitations are visible.

## Known issues and risks

- The issue draft still describes `requirements.txt` and a `backend/` tree. `Plan.md`
  supersedes that layout. The draft has not been edited.
- D-007, D-009, and P-003 through P-006 are not accepted. D-005, D-006, D-008,
  D-010 through D-012, and P-002 are accepted; D-006 resolves P-001.
- External NAIP and rootfast behavior has not been verified.
- The Woodloch candidate may contain few sidewalk-to-curb strips.
- The current Woodloch candidate is slightly over the accepted search-area cap
  under the Milestone 1 projected measurement and must be reduced or replaced.
- Ground-truth locations, licensing notes, and annotation method are undecided.
- Detection quality is unmeasured. The raster-only detector cannot confirm a legal
  sidewalk.
- The area-search and plant-recommendation success contracts remain
  `501 not_implemented` stubs until their detection and plant-service checkpoints
  are accepted. Checkpoint 2a exposes imagery metadata separately at
  `POST /api/imagery/search` without exposing signed asset URLs.
- Paused GitHub workflows can still diverge from this harness if they are re-enabled
  without a new decision.

## Audit log

### 2026-12-01 — Long-horizon harness created

- Added `Prompt.md`, `Plan.md`, `Implement.md`, and `Documentation.md`.
- Mapped the seven drafted issues into dependency-aware milestones.
- Preserved uv and added human gates for dependencies, architecture choices,
  external actions, and data-policy decisions.
- Marked all implementation milestones not started; no product implementation was
  claimed.

### 2026-12-01 — Vertical frontend slices added

- Added frontend deliverables and browser smoke tests to the imagery, detection, and
  plant-recommendation milestones.
- Reframed Milestone 5 as integrated frontend and UX hardening.
- No implementation status changed.

### 2026-12-01 — Harness tightened for review

- Froze the uv target layout and barred `frontend/` until the toolchain is accepted.
- Split Milestones 2–4 into backend, UI, and live-smoke checkpoints.
- Set a proposed 500 m / 0.25 km² search cap and a raster-only detector rule.
- Defined width, area, and confidence so the detector does not invent them.
- Added fixture rules: JSON and synthetic arrays, no GeoTIFF fixtures.
- Recorded a Woodloch candidate box and marked it unapproved for live calls.
- Recorded paused GitHub workflows as a proposed operating rule.
- Added pending decisions for the HTTP framework, frontend toolchain, plant source,
  ranking weights, invasive-species source, and pilot-box confirmation.
- No product code was changed, and no proposed decision was marked accepted.

### 2026-12-03 — Milestone 0 operating decisions accepted

- Accepted the target layout in D-005.
- Accepted FastAPI and Uvicorn for the Milestone 0 health endpoint in D-006,
  resolving P-001.
- Recorded D-010 as the accepted operating constraint: GitHub agentic workflows
  stay paused and local Codex tasks require explicit human authorization.
- No product code or dependencies were changed.

### 2026-12-03 — Search-area cap accepted

- Accepted the 500 m longer-side and 0.25 km² area limits in D-008.
- Required measurement in a documented projected CRS and rejection before any
  imagery lookup, signing, or download.
- No product code or dependencies were changed.

### 2026-12-03 — Frontend toolchain accepted

- Accepted Vite, React, and MapLibre in P-002.
- Kept frontend creation gated on acceptance of checkpoint 2a; this decision does
  not authorize starting checkpoint 2b.
- No product code or dependencies were changed.

### 2026-12-03 — Milestone 0 ready for review

- Added the FastAPI application and stable `GET /health` response.
- Added FastAPI and Uvicorn as the approved production dependencies and `httpx2`
  as a development-only dependency for the in-process endpoint test.
- Added one deterministic health test and documented setup, server commands,
  layout ownership, and the local Codex contribution workflow.
- Verified the documented Uvicorn command over localhost: HTTP 200 with
  `{"status":"ok"}`.
- `uv sync --locked`, Ruff lint, Ruff formatting, mypy, and pytest all passed;
  pytest collected and passed one test.
- Did not create frontend or later-milestone directories and did not modify or run
  the paused GitHub workflows.
- Set Milestone 0 to review. Milestone 1 remains unauthorized.

### 2026-12-03 — Milestone 1 ready for review

- Added typed health, area-search, GeoJSON detection-result, plant-recommendation,
  provenance, and shared error contracts.
- Added checked request and response examples to OpenAPI for `GET /health`,
  `POST /api/areas/search`, and `GET /api/strips/{strip_id}/plants`.
- Normalized request failures to the shared error envelope and enforced D-008 using
  the documented local projected measurement before the area-search stub boundary.
- Kept valid area and plant calls as explicit `501 not_implemented` stubs; no
  imagery, detector, plant source, ranking policy, frontend, or live call was added.
- Added deterministic contract, boundary, error, and OpenAPI tests. Required
  validation and the additional mypy check passed with 16 tests.
- Reconciled D-009 with the implemented cap: its current coordinates are slightly
  oversize and remain unapproved.
- Set Milestone 1 to review. Checkpoint 2a remains unauthorized.

### 2026-12-06 — Checkpoint 2a gates accepted

- Accepted the deterministic fixture policy in D-011.
- Approved `pystac-client`, `planetary-computer`, `rasterio`, and `numpy` as the
  only new production dependencies for checkpoint 2a in D-012.
- Did not add or install dependencies and did not start checkpoint 2a.

### 2026-12-06 — Checkpoint 2a ready for review

- Added the four dependencies accepted in D-012 through uv and updated the
  generated lockfile.
- Added a replaceable imagery catalog and clipping boundary, a Planetary Computer
  NAIP adapter, newest-full-coverage item selection, optional-year filtering,
  internal asset signing, and bounded raster window reads.
- Added `POST /api/imagery/search`; its response contains item metadata, an
  EPSG:4326 footprint, native raster CRS, dimensions, and band order, but no asset
  URL or signing credentials.
- Added recorded unsigned STAC JSON and synthetic in-memory raster tests covering
  selection, no coverage, invalid and oversize bounds, signing and catalog
  failures, CRS transformation, windowed reads, and safe API responses.
- Did not make a live catalog or raster request, commit a GeoTIFF, create the
  frontend, or start checkpoint 2b.
- `uv sync --locked`, Ruff lint, Ruff formatting, mypy, and pytest pass; pytest
  collects and passes 32 tests. The test run reports one deprecation warning from
  `planetary-computer`'s internal Pydantic configuration.

### 2026-12-07 — Checkpoint 2a accepted

- Human review accepted the checkpoint 2a implementation and documentation.
- Marked checkpoint 2a complete. Checkpoint 2b remains not started and requires
  explicit authorization.
- No live imagery request was run; checkpoint 2c still requires checkpoint 2b
  acceptance and an accepted pilot box.
