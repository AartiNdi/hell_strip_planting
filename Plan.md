# Hell Strip Identifier — Milestone Plan

## How to use this plan

Work on one active milestone at a time. Milestones 2, 3, and 4 are split into
checkpoints. A checkpoint is the review unit: stop at the end of it, even if later
checkpoints in the same milestone are already specified.

Before implementation, confirm scope and human gates. After a checkpoint, run the
listed validation, repair failures, update `Documentation.md`, and obtain review
before starting the next checkpoint or a dependent milestone.

Status values: `not started`, `in progress`, `blocked`, `review`, or `complete`.

`Plan.md` supersedes the order and file layout in `github-issues-draft.md`.

## Intended repository layout

The existing uv project stays the root. Create directories only when the milestone
that needs them is authorized.

```text
hell-strip-planting/
├── src/hell_strip_planting/
│   ├── __init__.py
│   ├── health.py              # Milestone 0; FastAPI GET /health
│   ├── contracts.py           # Milestone 1; models and examples
│   ├── imagery/               # Checkpoint 2a
│   ├── detection/             # Checkpoint 3a
│   └── plants/                # Checkpoint 4a
├── tests/
│   └── fixtures/              # JSON and synthetic data only; no GeoTIFFs
├── frontend/                  # Do not create until the toolchain gate is accepted
├── data/ground_truth/         # Milestone 6, after pilot blocks are approved
├── pyproject.toml
├── uv.lock
├── Prompt.md
├── Plan.md
├── Implement.md
└── Documentation.md
```

Do not add `requirements.txt`, `backend/`, `ml/`, `infra/`, or `docker-compose.yml`
as a second project structure. Agentic workflow files under `.github/workflows/`
stay paused and are not part of the implementation path.

## Milestone 0 — Repository baseline

**Status:** completed 
**Relatedissue:** Project scaffolding and monorepo structure

### Outcome

Establish the uv layout above, development documentation, a minimal health check,
and the validation baseline needed by later work.

### Scope

- Document this layout and which milestone owns each directory.
- Add a FastAPI application with a stable `GET /health` endpoint and document the
  Uvicorn command that serves it.
- Add FastAPI and Uvicorn through uv and review the generated lockfile change.
- Establish `tests/` and one health-check test that does not use the network.
- Document setup, the paused GitHub workflows, and the local Codex contribution
  workflow.
- Do not create `frontend/`.
- Do not add container orchestration.

### Human gates

- FastAPI and Uvicorn are approved by D-006. Do not add another production
  dependency without a separate accepted decision.
- P-002 accepts Vite, React, and MapLibre, but do not scaffold the frontend in this
  milestone.

### Acceptance criteria

- The layout above is documented, and Milestone 0 creates only the health-check
  pieces it needs.
- No `frontend/` directory and no `requirements.txt` exist as part of this work.
- `uv sync --locked` succeeds.
- The documented command serves `GET /health` with HTTP 200 and the stable JSON
  body `{"status": "ok"}`.
- Required repository validation passes.

### Validation

```bash
uv sync --locked
uv run ruff check .
uv run ruff format --check .
uv run pytest
```

## Milestone 1 — API contracts

**Status:** complete
**Related issue:** Core API surface and schemas

### Outcome

Define stable request, response, GeoJSON, error, and domain contracts before major
service implementations depend on them.

### Scope

- Cover health, area search, oversize-bounds rejection, detection results, and
  plant recommendations.
- Express contracts as typed FastAPI request and response models with checked
  example payloads.
- Publish those contracts and examples through the application's OpenAPI schema.

### Acceptance criteria

- Health, area search, detection, and plant recommendation contracts are clear.
- Oversize boxes are a specified client error and are rejected before imagery work.
- GeoJSON output is consistently EPSG:4326.
- Contract tests pass without network access.
- OpenAPI contains the accepted contracts and examples.

### Validation

- Run all repository validation.
- If OpenAPI exists, inspect it against the example payloads.
- Exercise health and representative stubbed contracts locally.

## Milestone 2 — NAIP imagery service

**Status:** complete
**Related issue:** NAIP STAC client and tile fetch service

### Outcome

Search, select, sign, and clip NAIP imagery for a capped bounding box through a
replaceable imagery interface, then let the UI inspect that result.

### Human gates

- Approve any new geospatial production dependency before adding it.
- Use the Vite, React, and MapLibre toolchain accepted in P-002. A different
  frontend framework or map library requires a new accepted decision.
- Use the pilot bounding box accepted in D-009 for checkpoint 2c.

### Checkpoint 2a — Imagery backend

- Implement the imagery interface with test doubles and recorded STAC JSON.
- Cover item selection, no coverage, invalid bounds, oversize bounds, and signing
  failure. Do not call the network from these tests.
- Do not commit GeoTIFFs or signed URLs.
- Stop for review. Do not start 2b in the same session unless the human allows it.

### Checkpoint 2b — Imagery UI

- Add the accepted Vite, React, and MapLibre toolchain only if it is not already
  present.
- Let the user enter or draw a box within the search-area cap and call the imagery
  API.
- Show metadata and an inspectable footprint, thumbnail, or bounded preview.
- Do not expose signed asset credentials.
- Show loading, no-coverage, invalid-input, and upstream-error states.
- Cover those states with mocked API tests.
- Stop for review.

### Checkpoint 2c — Live imagery smoke

- Run one bounded live search and clip for the accepted pilot box.
- Record the date, box, and result in `Documentation.md`.
- Complete a browser smoke test from box selection through visible metadata or
  preview.
- Do not commit the downloaded raster.

### Acceptance criteria

- 2a, 2b, and 2c are each reviewed.
- CRS, band ordering, and signing behavior are documented.
- No full tiles or large generated rasters are committed.

### Validation

- Run all repository validation at each checkpoint.
- At 2b and 2c, run the frontend lint, test, type-check, and build commands
  recorded in `Documentation.md` after they exist.
- At 2c, run the live smoke test separately from deterministic tests.

## Milestone 3 — Baseline detection

**Status:** complete
**Related issue:** Baseline hell-strip detection pipeline

### Outcome

Produce explainable candidate polygons from clipped imagery with configurable
geometry filters and a replaceable detector boundary, then show them on the map.

The baseline is raster-only. Do not add OpenStreetMap or another road, sidewalk, or
parcel source.

### Checkpoint 3a — Detector backend

- Expose a typed detector function. Tests pass synthetic arrays, not GeoTIFFs.
- Cover polygon filtering, CRS conversion, width and area calculation, and
  representative empty or degenerate inputs.
- Candidate output validates as GeoJSON in EPSG:4326.
- `estimated_width_m` and `confidence` match the definitions in `Prompt.md`.
- Stop for review.

### Checkpoint 3b — Detection UI

- Invoke detection for the selected area and draw candidate polygons.
- Distinguish loading, empty, error, selected, and unselected states.
- Selecting a polygon shows area, estimated width, confidence, and any other
  returned diagnostics, including the raster-only limitation.
- Cover rendering and selection with GeoJSON fixtures.
- Stop for review.

### Checkpoint 3c — Pilot inspection

- Generate a bounded, browser-renderable true-color RGB preview from the same
  clipped NAIP raster used for candidate detection. Include georeferencing needed
  to align the preview with the EPSG:4326 candidate polygons in MapLibre.
- Display the preview beneath the candidate polygons with selectable overlays
  and controls to show or hide the imagery and candidate layers for inspection.
- Preserve the search-area cap and keep signed asset URLs and credentials on the
  backend. Use existing dependencies where possible; new production dependencies
  require approval.
- Verify preview generation, spatial alignment, loading and error behavior
  using synthetic raster data and mocked frontend responses.
- Run detection on the accepted pilot clip and keep a small inspectable GeoJSON
  example. Do not commit the source raster.
- Record false-positive patterns, including trees, driveways, medians, shadows, and
  missing sidewalk confirmation.
- Complete a browser smoke test from area selection through visible aerial
  imagery, aligned candidate overlays, and selected polygon inspection.

### Acceptance criteria

- 3a, 3b, and 3c are each reviewed.
- Limitations are recorded in `Documentation.md`.

### Validation

- Run all repository validation at each checkpoint.
- At 3b and 3c, run the recorded frontend commands.
- At 3c, inspect pilot output against the source imagery without committing it.

## Milestone 4 — Plant recommendations

**Status:** complete; checkpoints 4a, 4b, and 4c accepted

**Related issue:** Plant recommendation engine using rootfast

### Outcome

Return location-based native-plant recommendations for a selected candidate and
display available plant attributes in the frontend. Weighted suitability ranking
is deferred under P-004. Results are ordered alphabetically by scientific name
for consistent browsing.

### Human gates

- Accept the plant-data source before checkpoint 4a.
- Accept the invasive-species sources before checkpoint 4a.
- The US Census Geocoder is accepted for county identification in checkpoint 4a.
- P-004 is deferred and does not block implementation of this baseline.

### Checkpoint 4a — Plant backend

- Isolate the external client behind an interface.
- Resolve the selected candidate's location and require county-level native
  status and successful invasive-species checks against both accepted sources.
- Return available plant attributes, including height, shade tolerance, growth
  habit, drought tolerance, mature width and pollinator value where documented.
  Clearly identify missing attributes without excluding otherwise eligible plants.
- Update the existing recommendation API contract, OpenAPI examples and contract
  tests to reflect unranked results and descriptive plant attributes.
- Tests cover eligibility, alphabetical ordering, missing data, fail-closed
  native and invasive filters, and caching with fixtures. They do not call the
  network.
- Each result includes provenance and the available plant attributes.
- Stop for review.

### Checkpoint 4b — Recommendation UI

- Selecting a candidate requests and displays eligible plants alphabetically,
  passing the selected candidate's longitude and latitude to the API.
- Support additional pages using `next_offset`, including screened pages with no
  eligible results when further source taxa remain.
- The UI shows available attributes, identifies missing information and explains
  that suitability for the particular planting strip has not been assessed.
- Empty, partial, and upstream-error responses are visible.
- Tests use mocked API responses.
- Stop for review.

### Checkpoint 4c — Live plant smoke

- Query the accepted source for the accepted Texas pilot location.
- Record the date, eligibility checks, attribute coverage and whether the returned
  plants are plausible for the location.
- Complete a browser smoke test from a selected polygon through visible
  recommendations.

### Acceptance criteria

- 4a, 4b, and 4c are each reviewed.
- Recommendations pass native and invasive-species eligibility checks, include
  available attributes and provenance, and have no suitability scores or weights.
- Missing attributes and the limits of location-based recommendations are visible.

### Validation

- Run all repository validation at each checkpoint.
- At 4b and 4c, run the recorded frontend commands.
- Keep live-query evidence separate from deterministic tests.

## Milestone 5 — Integrated frontend and UX hardening

**Status:** complete (human accepted)

**Related issue:** Frontend map skeleton with overlay support

### Outcome

Harden the vertical slices from checkpoints 2b, 3b, and 4b into one accessible
primary flow. Do not introduce the frontend for the first time here.

### Human gates

- The frontend framework and mapping library must already have been accepted before
  checkpoint 2b. Do not reopen that choice here unless the human asks.

### Acceptance criteria

- The map integrates imagery status, GeoJSON, polygon selection, and plant
  recommendations as one flow.
- Search and selection states are understandable and recover from errors.
- Cross-component API errors use the shared error shape.
- Frontend lint, tests, type checking, and production build pass.
- Basic keyboard access and responsive layout are verified.

### Validation

- Run all repository validation.
- Run the recorded frontend lint, test, type-check, and build commands.
- Complete and record the primary-flow smoke test.

## Milestone 6 — Ground truth and evaluation

**Status:** complete (human accepted)

**Related issue:** Pilot ground-truth samples and evaluation notes

### Outcome

Create a small, reviewable evaluation dataset and document how detector quality will
be assessed and improved.

### Human gates

- Approve selected pilot blocks and licensing or provenance notes (accepted in
  D-015).
- Approve manual annotation and evaluation metrics (accepted in D-016).
- Human-review all ground-truth geometry, including uncertain and reviewed
  areas, before running the detector evaluation (accepted).

### Acceptance criteria

- Ground-truth GeoJSON exists for approved representative blocks.
- Data provenance and the annotation method are documented.
- Evaluation code or instructions produce repeatable results.
- Dataset limits and the raster-only detector limits are explicit.

### Validation

- Validate GeoJSON structure and CRS.
- Run all repository validation and the documented evaluation procedure.

The draft annotations and evaluation protocol are in
`data/ground_truth/`. Geometry was accepted before the evaluation procedure was implemented and run.

## Milestone 7 — Integrated review

**Status:** complete (local prototype integrated review human accepted)

### Outcome

Verify the full local flow, reconcile documentation with observed behavior, and
prepare a human-reviewed release candidate without deploying automatically.

### Acceptance criteria

- The primary flow succeeds for an approved pilot area inside the search-area cap.
- All required validation passes from a clean environment.
- Security, privacy, dependency, data-license, and accessibility concerns are
  reviewed.
- `Documentation.md` matches operation, decisions, and limitations.
- A human approves the final changes before any merge or release.

## Decision notes

- The existing uv project is authoritative. Do not add `requirements.txt`.
- Prefer interfaces and deterministic fixtures over live-service tests.
- The baseline detector is raster-only. A vector road or sidewalk source requires a
  new accepted milestone.
- Begin with a measurable heuristic detector before considering a custom model.
- Define API contracts before the services and UI that depend on them.
- Deliver checkpoints 2b, 3b, and 4b as tested UI slices. Milestone 5 hardens them.
- Do not implement a checkpoint whose human gate is still pending.
