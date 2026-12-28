# Hell Strip Identifier — Status and Audit Log

This file records observed progress, decisions, validation evidence, blockers, and
operating instructions. Update it continuously according to `Implement.md`.

Proposed decisions are not accepted. Do not implement from a proposal.

## Current status

**Active milestone:** Milestone 7 accepted and complete

**Overall state:** Milestones 0–7 are accepted and complete. Checkpoint 4c passed
the live D-009 API and browser smoke checks. Milestone 5 has implemented the
integrated frontend, passed the primary-flow browser fixture smoke test, and
passed all required repository validation. The human tested and accepted Milestone 5.
Milestone 6 has produced human-accepted annotations for three approved pilot blocks,
with source provenance, explicit reviewed and uncertain areas, and measured
baseline detector accuracy. The human accepted Milestone 6.
Milestone 7 reproduced the integrated live workflow from a clean installation,
completed the security, privacy, dependency, licensing and accessibility
reviews, and documented the remaining public-release limitations. The human
accepted the local exploratory prototype and the Milestone 7 changes.

**Next action:** All planned milestones are complete. Further detector
improvements or release work require separate human authorization.
P-004 remains deferred. Any fallback plant-data source requires separate approval.

## Milestone status

| Milestone | Status | Evidence | Next step |
| --- | --- | --- | --- |
| 0 — Repository baseline | complete | Health API, setup docs, and one deterministic test; required validation passes |  |
| 1 — API contracts | complete | Typed contracts, checked OpenAPI examples, capped bounds validation, and deterministic tests; required validation passes |  |
| 2a — Imagery backend | complete | Human-accepted replaceable NAIP catalog and clipping service, safe metadata API, recorded STAC JSON and synthetic raster tests; required validation passes |  |
| 2b — Imagery UI | complete | Bounding-box UI, provider-free MapLibre footprint, metadata and error states, and 8 deterministic tests; required validation passes |  |
| 2c — Imagery live smoke | complete | Human-accepted live search, bounded clip, and browser smoke for D-009 with and without a year; required validation passes |  |
| 3a — Detector backend | complete | Accepted after review; replaceable NDVI and geometry detector, working area-search API, and 10 deterministic tests |  |
| 3b — Detection UI | complete | Human-accepted candidate search, selectable MapLibre polygons, fixture-based UI tests, and browser-verified rendering |  |
| 3c — Pilot inspection | complete | Human-accepted D-009 live 2024 NAIP preview and five candidate polygons; browser-verified selection and toggles, saved GeoJSON, and passing validation |  |
| 4a — Plant backend | complete | Human-accepted location-based plant API; both invasive-list checks, attributes, pagination, provenance, caching, 30 plant tests and successful live API retest |  |
| 4b — Recommendation UI | complete | Human-accepted plant panel, interior location, provenance, pagination, missing-data and error states; 30 frontend tests, browser fixture verification and human testing |  |
| 4c — Plant live smoke | complete | Human-accepted live D-009 plant pages, fresh provider verification, eligibility and attribute audit of 20 taxa, browser smoke, and passing validation |  |
| 5 — UX hardening | complete | Human-tested and accepted integrated map and plant layout, shared API errors, search recovery, keyboard access, responsive browser checks, 38 passing frontend tests and all repository validation |  |
| 6 — Ground truth | complete | Human accepted all 18 annotations and the repeatable three-block baseline evaluation with zero overlap and recorded limitations |  |
| 7 — Integrated review | complete | Human-accepted clean locked install, passing backend and frontend validation, live browser flow and three pilot detections, local security/privacy improvements, licensing and accessibility review |  |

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
**Rationale:** A heuristic detector and explicit plant eligibility rules can be
measured and replaced later without committing prematurely to a model architecture.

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

**Status:** accepted

**Decision:** Milestone 3 uses a raster-only baseline detector. It must not use
external road, sidewalk, parcel, curb, or other vector reference datasets as
detection inputs. The detector may return candidate polygons as GeoJSON output.

**Consequence:** Checkpoint 3a may be explicitly authorized without adding an
external vector data source. Any later vector reference input requires a separate
accepted decision.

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

### D-009 — Pilot box

**Status:** accepted

**Place:** Woodloch, Montgomery County, Texas.

**EPSG:4326 box:** west -95.4115, south 30.2165, east -95.4105, north 30.2175.

**Cap measurement:** about 96.194 m by 111.319 m (about 10,708.268 m²) under the
accepted Milestone 1 projection, within the D-008 limits.

**Evidence:** A human-run 2024 search returned NAIP item
`tx_m_3009553_ne_15_060_20241013`, and the checkpoint 2b frontend displayed the
result. Checkpoint 2c repeated the live search with and without `year: 2024`; both
requests returned and clipped the same item, and the yearless browser flow displayed
its footprint and metadata.

**Caveat:** The box may contain too few sidewalk-to-curb strips, so later detection
work may need a different accepted pilot if visual inspection finds it unsuitable.

**Unblocks:** the pilot-box gate for checkpoints 2c, 3c, and 4c. Starting each
checkpoint still requires its other gates and explicit human authorization.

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

### D-013 — Checkpoint 2b frontend dependencies and boundaries

**Status:** accepted

**Decision:** Use npm, TypeScript, Vite, React, and MapLibre for checkpoint 2b.
Production packages are limited to `react`, `react-dom`, and `maplibre-gl`.
Development packages are limited to the Vite/TypeScript build tools, ESLint and
its React/TypeScript support, Vitest with jsdom and Testing Library, and required
type definitions.

**Consequence:** Checkpoint 2b may create the locked `frontend/` project and mocked
UI tests. It must not add a drawing plugin, choose an external basemap provider,
make live Planetary Computer calls in automated tests, or begin checkpoint 2c.

### D-014 — Checkpoint 4a county identification and dependencies

**Status:** accepted

**Decision:** Use the [US Census Geocoder](https://geocoding.geo.census.gov/geocoder/Geocoding_Services_API.html)
to identify the county from a selected candidate's coordinates. Use Rootfast and
both sources accepted in P-005 for plant recommendations. Use existing production
dependencies and the Python standard library. P-004 remains deferred.

**Consequence:** Checkpoint 4a is authorized. No additional production packages
or fallback provider are approved. The Texas invasive lists limit initial plant
coverage to Texas counties. Checkpoints 4b and 4c require separate authorization.

### D-015 — Milestone 6 pilot blocks and imagery provenance

**Status:** accepted (2026-12-27)

**Decision:** Approve three Montgomery County, Texas pilot blocks for ground-truth
annotation, including the original D-009 pilot and two blocks in ZIP 77304.
Use their October 13, 2024 USDA NAIP imagery (0.6 m acquisition resolution).

| Block | EPSG:4326 bounds (west, south, east, north) | Matching Planetary Computer NAIP item | USDA object ID |
| --- | --- | --- | ---: |
| Lake Day Drive, Grand Central Park | `[-95.4738,30.2707,-95.4716,30.2727]` | `tx_m_3009545_sw_15_060_20241013` | 174847 |
| Graystone Hills Drive | `[-95.4975,30.3399,-95.4953,30.3419]` | `tx_m_3009545_nw_15_060_20241013` | 174845 |
| Woodloch (D-009) | `[-95.4115,30.2165,-95.4105,30.2175]` | `tx_m_3009553_ne_15_060_20241013` | 174812 |

Both new blocks measure approximately 211 m × 223 m under D-008, and Woodloch
approximately 96 m × 111 m. USDA's imagery catalog reports the matching original
tile names, and its Texas 2024 flight index confirmed the same acquisition date
and four-band imagery at the three locations. All three blocks were visually
inspected using those tiles.

**Licensing resolution for this milestone:** The USDA [federal data catalog](https://catalog.data.gov/dataset/national-agriculture-imagery-program-naip-imagery)
and [USGS NAIP imagery service](https://imagery.nationalmap.gov/arcgis/rest/services/USGSNAIPImagery/ImageServer/)
describe NAIP as public domain. USDA requests appropriate
[imagery credit](https://www.fsa.usda.gov/help/policies-and-links). Planetary
Computer's [collection metadata](https://planetarycomputer.microsoft.com/api/stac/v1/collections/naip)
still declares `proprietary`; the reason has not been verified. The human
approved direct USDA imagery for annotation. The existing Planetary Computer
pipeline remains the source of detector predictions. No Planetary Computer
imagery will be redistributed with the annotations. The exact USDA reference
service, tile IDs, georeferencing and credit are recorded in
`data/ground_truth/manifest.json` and its README.

**Consequence:** The pilot and annotation-provenance gate for Milestone 6 is
satisfied. The revised evaluation dataset has one human-identified positive
at Lake Day and negative examples at Graystone and Woodloch. This
does not change the production imagery provider or add vector data inputs.

### D-016 — Milestone 6 manual ground truth and evaluation metrics

**Status:** accepted (2026-12-27); all 18 features human accepted in review.json.

**Decision:** Independently trace ground-truth polygons manually from the
approved USDA imagery. Evaluate the existing raster-only detector with
precision, recall, F1 score, and Intersection over Union (IoU). Use existing
dependencies. The human explicitly authorized the initial annotation stage
and asked to stop for review of the polygons.

**Annotation method:** Distinguish visible traditional sidewalk-to-curb strip
polygons, explicit reviewed windows and uncertain areas. Only the union of
reviewed windows after excluding uncertain areas is eligible for scoring.
Other ground, including unresolved obscured areas, stays unscored. The human
specifically identified LD-R03 as a planting strip; its earlier exclusion as a
median is superseded for this dataset. The documented evaluation method
uses a common 0.6 m projected grid and area-based metrics with explicit
denominator handling.

**Consequence:** Milestone 6 annotation work is authorized. The human must
review and approve the individual labels and review masks before the detector
evaluation is implemented or run.

## Accepted technology decisions

### P-002 — Frontend toolchain

**Status:** accepted

**Decision:** Use Vite, React, and MapLibre for the frontend beginning at checkpoint
2b.

**Consequence:** Checkpoint 2b may create `frontend/`, its package-manager lockfile,
and the dependencies required by this accepted stack after checkpoint 2a is
accepted. This decision does not authorize starting 2b early or substituting a
different framework or map library.

### P-003 — Plant-data source

**Status:** accepted (option 3)

**Decision:** Use [Rootfast](https://rootfast.org/docs/) as the primary plant-data
source. Use a separately human-approved fallback when a required field is missing.
The feasibility assessment below records the observed trait coverage. No fallback
source has been approved yet.

### P-005 — Invasive-species source

**Status:** accepted

**Decision:** Check both the [Texas Department of Agriculture noxious and invasive
plant list](https://texasagriculture.gov/Regulatory-Programs/Plant-Quality/Noxious-and-Invasive-Plants)
and the [Texas Invasive Species Institute invasive plant list](https://tsusinvasives.org/database/invasive-plants.html).
Exclude plants flagged by either source, account for scientific-name synonyms,
and omit plants when invasive status cannot be established reliably. Record
source provenance and the outcome of both checks.

## Deferred decisions

### P-004 — Ranking weights

**Status:** deferred by human decision; does not block checkpoint 4a.

**Decision:** Deliver Milestone 4 without weighted suitability ranking. Return
eligible locally native plants alphabetically by scientific name, with available
attributes and provenance. Missing optional attributes are disclosed. Native
status and invasive-species checks remain required eligibility criteria.

The original proposed weights are retained below for future review.

| Rule | Proposed value | Role |
| --- | --- | --- |
| Native status | required | Omit the plant when unknown |
| Invasive status | exclude | Omit when listed or unknown |
| Mature height | weight 0.30 | Prefer height at or below 1 m |
| Full sun | weight 0.25 | Prefer full sun |
| Drought tolerance | weight 0.25 | Prefer drought tolerant |
| Compact form | weight 0.10 | Prefer a narrow habit |
| Pollinator value | weight 0.10 | Prefer documented pollinator value |

**Rationale:** The Montgomery County sample shows substantial missing trait data
and no direct measure of mature spread or pollinator value. Revisit the weights
after assessing complementary sources and missing-data handling.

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

Outcome: checkpoint 2a was accepted on 2026-12-07. Checkpoint 2b was subsequently
authorized, implemented, reviewed, and accepted on 2026-12-07.

### 2026-12-07 — Checkpoint 2b

| Command | Result | Evidence |
| --- | --- | --- |
| `npm ci` | passed with one install-script notice | Installed and audited 248 packages; 0 vulnerabilities; optional `fsevents` install script was not approved or run |
| `npm run lint` | passed | ESLint reported no issues |
| `npm run test` | passed | 8 mocked UI and MapLibre tests passed; no live service calls |
| `npm run typecheck` | passed | TypeScript reported no errors |
| `npm run build` | passed with one bundle-size warning | Vite produced the production build; the MapLibre-containing JavaScript bundle is 1,298.73 kB (365.95 kB gzip) |
| `uv sync --locked` | passed | Resolved 70 packages; lockfile unchanged |
| `uv run ruff check .` | passed | All checks passed |
| `uv run ruff format --check .` | passed | 21 files already formatted |
| `uv run pytest` | passed with one upstream warning | 32 tests passed; `planetary-computer` emitted its existing Pydantic deprecation warning |
| `uv run mypy src tests` | passed | No issues found in 10 source files |
| Idle-page browser inspection at `http://127.0.0.1:4173` | passed | Bounds form, search limits, empty result state, and desktop layout rendered; the form was not submitted |

Outcome: checkpoint 2b was accepted on 2026-12-07. No external basemap, drawing
plugin, or checkpoint 2c work was added during its implementation.

### 2026-12-07 — Checkpoint 2c

| Command | Result | Evidence |
| --- | --- | --- |
| Live `ImageryService.fetch` for D-009 with `year=2024` | passed | Returned `tx_m_3009553_ne_15_060_20241013`; clipped EPSG:26915 raster window was 165 × 189 pixels with red, green, blue, and NIR bands |
| Live `ImageryService.fetch` for D-009 without a year | passed | Returned and clipped the same item and metadata; the earlier `no_coverage` result was not reproduced |
| Live `POST /api/imagery/search` with and without `year: 2024` | passed | Both bounded requests returned HTTP 200 with the same credential-safe metadata |
| Browser smoke test at `http://127.0.0.1:5174` with the year blank | passed | The accepted bounds submitted through the current Vite proxy; the footprint rendered and the selected item, acquisition date, CRS, dimensions, and band order were visible |
| `uv sync --locked` | passed | Resolved 70 packages; checked 68 packages |
| `uv run ruff check .` | passed | All checks passed |
| `uv run ruff format --check .` | passed | 21 files already formatted |
| `uv run pytest` | passed with one upstream warning | 32 tests passed; `planetary-computer` emitted its existing Pydantic deprecation warning |
| `uv run mypy src tests` | passed | No issues found in 10 source files |
| `npm ci` | passed with one install-script notice | Installed and audited 248 packages; 0 vulnerabilities; optional `fsevents` install script was not approved or run |
| `npm run lint` | passed | ESLint reported no issues |
| `npm run test` | passed | 8 mocked UI and MapLibre tests passed; no live service calls |
| `npm run typecheck` | passed | TypeScript reported no errors |
| `npm run build` | passed with one bundle-size warning | Vite built the frontend; the MapLibre-containing JavaScript bundle remains 1,298.73 kB (365.95 kB gzip) |

Outcome: checkpoint 2c was accepted on 2026-12-07. No product code, production
dependency, external basemap, downloaded raster, or Milestone 3 work was added.

### 2026-12-07 — Checkpoint 3a

| Command | Result | Evidence |
| --- | --- | --- |
| `uv sync --locked` | passed | Resolved 70 packages; checked 68 packages; no dependency changes |
| `uv run ruff check .` | passed | All checks passed |
| `uv run ruff format --check .` | passed | 26 files already formatted |
| `uv run pytest tests/test_detection.py` | passed | 10 synthetic detector and boundary tests passed without network access |
| `uv run pytest` | passed with one upstream warning | 41 tests passed; `planetary-computer` emitted its existing Pydantic deprecation warning |
| `uv run mypy src tests` | passed | No issues found in 14 source files |
| `npm ci` | passed with one install-script notice | Installed and audited 248 packages; 0 vulnerabilities; optional `fsevents` install script was not approved or run |
| `npm run lint` | passed | ESLint reported no issues |
| `npm run test` | passed | 8 existing mocked frontend tests passed; checkpoint 3b was not started |
| `npm run typecheck` | passed | TypeScript reported no errors |
| `npm run build` | passed with one bundle-size warning | Vite built the unchanged frontend; the existing MapLibre bundle warning remains |

Outcome: checkpoint 3a was accepted on 2026-12-13. No live imagery request,
external vector reference data, new dependency, frontend detection work, or
checkpoint 3b work was added.

### 2026-12-25 — Checkpoint 3b

| Command | Result | Evidence |
| --- | --- | --- |
| `uv sync --locked` | passed | Resolved 70 packages and checked 68 packages |
| `uv run ruff check .` | passed | All checks passed |
| `uv run ruff format --check .` | passed | 26 files already formatted |
| `uv run pytest` | passed with existing warning | All 41 backend tests passed. The Planetary Computer dependency emitted its Pydantic deprecation warning. |
| `uv run mypy src tests` | passed | No issues in 14 source files |
| `uv run --no-sync npm ci --offline --ignore-scripts` | passed | Installed 248 packages from the cache |
| `uv run npm run lint` | passed | ESLint reported no issues |
| `uv run npm run test` | passed | 14 tests, including fixture-based detection requests, loading, empty, error, retry, overlay, and selection coverage |
| `uv run npm run typecheck` | passed | TypeScript reported no errors |
| `uv run npm run build` | passed with existing warning | Vite built the production bundle and reported the chunk-size warning (1,302.19 kB JavaScript, 366.94 kB gzip) |

Outcome: checkpoint 3b is ready for review. Validation ran in the original project
on branch `milestone3b`. Live pilot inspection and the end-to-end detection
browser smoke test are scheduled for checkpoint 3c.

### 2026-12-25 — Checkpoint 3b map rendering repair

| Command or check | Result | Evidence |
| --- | --- | --- |
| `uv sync --locked` | passed | 70 packages resolved, 68 checked |
| `uv run ruff check .` | passed | All checks passed |
| `uv run ruff format --check .` | passed | 26 files already formatted |
| `uv run pytest` | passed with existing warning | 41 tests passed; existing Planetary Computer Pydantic deprecation warning |
| `uv run mypy src tests` | passed | No issues in 14 source files |
| `uv run --no-sync npm ci --offline --ignore-scripts` | passed | 248 packages installed from cache; audit reported zero vulnerabilities |
| `uv run npm run lint` | passed | ESLint reported no issues |
| `uv run npm run test` | passed | 14 tests passed, including explicit worker setup before map construction and selection before layer initialization |
| `uv run npm run typecheck` | passed | TypeScript reported no errors |
| `uv run npm run build` | passed with existing warning | Vite emitted a separate 524.31 kB MapLibre worker; main bundle 1,302.26 kB (367.00 kB gzip) |
| Browser verification at `http://127.0.0.1:5173/` | passed | Existing user-run D-009 response (5 candidates, acquisition year blank) rendered an orange boundary and green polygons. Selecting strip-003 from the list and directly on the map highlighted it purple and displayed its metrics. Clicking the map background cleared the selection. |

Outcome: the reported blank map was resolved. The browser verification reused
the already-returned detection result after Vite hot reloaded the repair.
The human accepted checkpoint 3b on 2026-12-25.

### 2026-12-25 — Checkpoint 3c implementation and partial verification

| Command or check | Result | Evidence |
| --- | --- | --- |
| `uv sync --locked` | passed | 70 packages resolved, 68 checked |
| `uv run ruff check .` | passed | All checks passed |
| `uv run ruff format --check .` | passed | 28 files already formatted |
| `uv run pytest` | passed with existing warning | 47 tests passed, including RGB preview, georeferencing, transparent pixels, bounded output, one fetch per request, and preview failure |
| `uv run mypy src tests` | passed | No issues in 16 source files |
| `uv run --no-sync npm ci --offline --ignore-scripts` | passed | 248 packages installed, zero audit vulnerabilities |
| `uv run npm run lint` | passed | ESLint reported no issues |
| `uv run npm run test` | passed | 17 tests including image source alignment, layer controls, preview status, and handling a missing preview |
| `uv run npm run typecheck` | passed | TypeScript reported no errors |
| `uv run npm run build` | passed with existing warning | Main JavaScript 1,304.28 kB (367.59 kB gzip); separate worker 524.31 kB |
| Synthetic browser verification | passed | The actual MapLibre map rendered a 120 × 120 RGB fixture and two polygons from the same synthetic raster. Both layer toggles and purple selection with measurements worked. Browser console reported no errors. |
| Live D-009 browser search, year 2024 | partial | The existing backend returned five candidates for the approved bounds, but its pre-3c response lacked the requested preview. The updated UI displayed the missing-preview message. |
| Live preview, pilot GeoJSON example, visual false-positive inspection | blocked | Shell DNS could not resolve Planetary Computer, shell loopback connection to the local API was unavailable, and the running backend needs a restart on the current branch. |

The temporary synthetic browser harness was removed. No raster was retained.
Resume with the local API and frontend running from this branch.

### 2026-12-25 — Checkpoint 3c live pilot and final validation

| Command or check | Result | Evidence |
| --- | --- | --- |
| Live area search with `include_preview=true`, D-009 bounds, year 2024 | passed | Two bounded requests through the current browser application returned five candidates and item `tx_m_3009553_ne_15_060_20241013`, acquired 2024-10-13 16:00 UTC; preview 169 × 193 pixels |
| Browser smoke at `http://127.0.0.1:5173/` | passed | Orange search boundary, geographically aligned green candidate polygons, and actual NAIP RGB imagery rendered; selecting strip-003 displayed its purple highlight and diagnostics |
| Live inspection with separate temporary response-capture page | passed | Toggled imagery and polygons independently, zoomed in, selected strip-003 from the list and directly on the map, and cleared selection by clicking the background; no browser warnings or errors were recorded |
| Pilot GeoJSON verification | passed | `data/pilot/woodloch_2024_candidates.geojson` contains all five returned geometries, measurements, and safe acquisition provenance; 9,036 bytes; parsed using the existing GeoJSON contract; compact JSON checksum matched captured response |
| `uv run ruff check .` | passed | All checks passed |
| `uv run ruff format --check .` | passed | 28 files already formatted |
| `uv run pytest` | passed with existing warning | 47 backend tests passed; existing Planetary Computer Pydantic deprecation warning |
| `uv run mypy src tests` | passed | No issues in 16 source files |
| `uv run npm run lint` | passed | ESLint reported no issues |
| `uv run npm run test` | passed | 17 frontend tests passed |
| `uv run npm run typecheck` | passed | TypeScript reported no errors |
| `uv run npm run build` | passed with existing warning | Vite completed the production build; existing bundle-size warning remains |

The backend restart resolved the live preview blocker. The live response-capture
page was removed after recording the five features. No raster or signed imagery
URL is included in the saved example. Checkpoint 3c was accepted on 2026-12-25.

#### D-009 visual inspection

The 2024 NAIP image shows predominantly tree canopy, shadows, and patches of
open ground. The short light-toned corridor crossing the scene is visible, but
a continuous street, curb, and sidewalk relationship could not be established
from this clip.

| Candidate | Area (m²) | Estimated width (m) | Confidence | Visual observation |
| --- | ---: | ---: | ---: | --- |
| strip-001 | 2.16 | 1.2 | 0.040122 | Tiny northern vegetation fragment |
| strip-002 | 2.16 | 1.2 | 0.043281 | Tiny northern fragment among vegetation |
| strip-003 | 121.68 | 12.362 | 0.075526 | Large irregular vegetation patch at the western edge, likely canopy or vegetation beside a clearing |
| strip-004 | 2.88 | 1.2 | 0.046466 | Small central fragment near the shaded vegetation/clearing transition |
| strip-005 | 5.04 | 1.8 | 0.096835 | Small western edge fragment near vegetation |

These are preliminary visual interpretations, with no confirmed sidewalk-to-curb
strip among the five candidates. The low scores are consistent with weak
vegetation/elongation fit. This pilot demonstrates canopy and fragmented
vegetation as plausible false-positive patterns, and shadows obscure ground
features. Driveways and medians were not identified with sufficient certainty;
they remain potential confounders requiring representative evaluation sites.
Two west-edge candidates extend slightly beyond the requested bounding box
(maximum approximately 1.64 m) because the detector uses the integer-pixel
native raster window around the projected request. Exact clipping to the
requested polygon is a follow-up for detection geometry if needed. The preview
and returned polygons align with the same underlying raster.

The saved GeoJSON represents detector predictions for inspection. Ground-truth
labels, calibrated confidence, and accuracy metrics require later evaluation.

### 2026-12-25 — Checkpoint 4a validation

Commands used `UV_CACHE_DIR=/tmp/hellstrip-uv-cache` because the default uv cache
was inaccessible in the local task environment. The locked environment was
synchronized offline before final validation.

| Command or check | Result | Evidence |
| --- | --- | --- |
| `uv sync --locked --offline` | passed | 70 packages resolved, 68 checked |
| `uv run --no-sync ruff check .` | passed | All checks passed |
| `uv run --no-sync ruff format --check .` | passed | 34 files already formatted |
| `uv run --no-sync mypy src tests` | passed | No issues in 22 source files |
| `uv run --no-sync pytest` | passed with existing warning | 76 tests passed, including 29 new plant tests; existing Planetary Computer Pydantic deprecation warning |
| `uv build --wheel --offline --out-dir /tmp/hellstrip-4a-wheel` | passed | Wheel includes `plants/tda_list.json` and the plant modules |
| `uv run --no-sync npm run lint` | passed | ESLint reported no issues |
| `uv run --no-sync npm run test` | passed | 17 existing frontend tests passed |
| `uv run --no-sync npm run typecheck` | passed | TypeScript reported no errors |
| `uv run --no-sync npm run build` | passed with existing warning | Main JavaScript 1,304.28 kB; existing MapLibre chunk-size warning |

Plant tests use fixture responses and a synthetic PDF. No automated test makes
external HTTP calls. The official TDA PDF was separately inspected to prepare the
source transcription. A live end-to-end plant search and browser integration
remain scoped to checkpoints 4b and 4c.

### 2026-12-26 — Checkpoint 4b validation

Commands used `UV_CACHE_DIR=/tmp/hellstrip-uv-cache` and the existing locked
environments. Frontend commands were run inside `frontend/`.

| Command or check | Result | Evidence |
| --- | --- | --- |
| `uv sync --locked --offline` | passed | 70 packages resolved, 68 checked |
| `uv run --no-sync ruff check .` | passed | All checks passed |
| `uv run --no-sync ruff format --check .` | passed | 34 Python files formatted |
| `uv run --no-sync mypy src tests` | passed | No issues in 22 source files |
| `uv run --no-sync pytest` | passed with existing warning | 77 backend tests; existing Planetary Computer Pydantic deprecation warning |
| `uv run --no-sync npm run lint` | passed | ESLint reported no issues |
| `uv run --no-sync npm run test` | passed | 30 frontend tests, including 13 new tests for candidate location and plant recommendation behavior |
| `uv run --no-sync npm run typecheck` | passed | TypeScript reported no errors |
| `uv run --no-sync npm run build` | passed with existing warning | Main JavaScript 1,311.96 kB (369.96 kB gzip); existing MapLibre chunk-size warning |
| Browser fixture verification | passed | Actual MapLibre map and synthetic RGB preview rendered. Map and list selection loaded recommendations; county, attributes, missing information and source links were visible. An empty intermediate page retained loaded plants, the final page appended the last plant, and a simulated TDA failure recovered on retry. Browser console had no errors or warnings. |

The fixture browser page and its temporary entry script were removed. No live
imagery or plant-provider requests were made. Checkpoint 4c remains unstarted.

### 2026-12-26 — Checkpoint 4c live pilot and validation

The live checks used the local backend at `127.0.0.1:8000` and frontend at
`127.0.0.1:5173`, running from the `milestone4c` project. Automated validation
used the existing locked environments and `UV_CACHE_DIR=/tmp/hellstrip-uv-cache`.
Frontend commands ran inside `frontend/`.

| Command or check | Result | Evidence |
| --- | --- | --- |
| Live plant API, D-009 strip-003, offsets 0 and 10 (10 taxa per page) | passed | HTTP 200 for both pages; 20 eligible records, 683 county source taxa, next offset 20; both responses conform to the typed contract |
| Fresh service check of offset 0 with a new in-memory cache | passed | All four approved providers responded; 26 outbound calls (22 Rootfast, 2 TDA, 1 TISI, 1 Census); result matched the captured HTTP response exactly |
| Live browser smoke at `http://127.0.0.1:5173/` | passed | D-009 year 2024 returned the expected 169 × 193 px NAIP image and five candidates. Selecting strip-003 displayed its purple overlay, measures, county context, ten plants, and source links. Load more appended ten further records; console showed no errors or warnings. |
| `uv sync --locked --offline` | passed | 70 packages resolved, 68 checked |
| `uv run --no-sync ruff check .` | passed | All checks passed |
| `uv run --no-sync ruff format --check .` | passed | 34 Python files formatted |
| `uv run --no-sync mypy src tests` | passed | No issues in 22 source files |
| `uv run --no-sync pytest` | passed with existing warning | 77 backend tests passed, including 30 plant tests; existing Planetary Computer Pydantic deprecation warning |
| `uv run --no-sync npm run lint` | passed | ESLint reported no issues |
| `uv run --no-sync npm run test` | passed | 30 frontend tests passed |
| `uv run --no-sync npm run typecheck` | passed | TypeScript reported no errors |
| `uv run --no-sync npm run build` | passed with existing warning | Main JavaScript 1,311.96 kB (369.96 kB gzip); existing MapLibre chunk-size warning |

#### D-009 live plant search and eligibility

- Tested on December 26, 2026, local time (CST), at approximately 18:59–19:02.
  Used the accepted Woodloch bounds and 2024 year to match checkpoint 3c. The
  selected strip-003 has area 121.68 m², estimated width 12.362 m, and heuristic
  confidence 0.075526. The aerial image and low confidence still warrant the
  earlier caution that this is an unconfirmed candidate near vegetation.
- The direct API query used the interior coordinate calculated from the saved
  3c strip-003 geometry: longitude `-95.4114757629828`, latitude `30.2170590005`.
  The browser independently selected strip-003 in the live search result.

```bash
curl 'http://127.0.0.1:8000/api/strips/strip-003/plants?longitude=-95.4114757629828&latitude=30.2170590005&offset=0&limit=10'
curl 'http://127.0.0.1:8000/api/strips/strip-003/plants?longitude=-95.4114757629828&latitude=30.2170590005&offset=10&limit=10'
```

- Both pages returned Montgomery County, Texas (FIPS `48339`) and approximate
  county-centroid hardiness zone `9a`. Rootfast reported 683 county-native taxon
  records before screening. The bounded sample examined the first 20 in
  alphabetical order; 20 passed screening, with zero native-status,
  invasive-list or identity omissions. These are source taxon records, including
  multiple infraspecific varieties (20 different scientific names and 15
  distinct common names). Eligibility of the remaining catalogue was not assessed.
  The returned Rootfast/USDA symbols were `ACAN11`, `ACANH2`, `ACGR2`, `ACMO4`,
  `ACRH`, `ACNE2`, `ACRU`, `ACOP`, `ACOPR`, `AGHY` on the first page and
  `AGPE`, `ALCA3`, `ALCAC`, `ALCAM`, `AMHY`, `AMBU`, `AMFR`, `AMBR2`, `ANMI4`,
  `ANGL2` on the second page.
- All 20 results passed typed-response validation, had exact county-native status,
  recorded scientific-name synonym checks and included both accepted invasive-list
  outcomes. Scientific-name ordering across both pages was correct. Every
  missing-attribute indicator matched its null value. The list revisions were
  consistent across all results:
  - TDA PDF SHA-256: `e3bf2eb4b405ae9933db98eea005deb3096ffcd6e4eac11cdc0b61770854ff9e`
  - TISI list SHA-256: `ceb7a7d7d435a1942f246a7f24830cf6189525184c4d9bfa4c1356408586a46b`
- A separate fresh-cache service call made 26 outbound requests to the accepted
  sources, including both current TDA page/PDF checks, and returned an exact
  model-level match to the first captured API page. This confirms the displayed
  result was reproducible independently of the running backend's local cache.
- The live sample had no rejected taxa; exclusion and fail-closed behavior
  remain covered by the deterministic plant tests. Absence from both lists
  establishes the implemented screening outcome, within the limits of the source
  scope and available scientific-name synonyms.

#### D-009 attribute coverage and plausibility

| Attribute | First page (10) | Second page (10) | Total available |
| --- | ---: | ---: | ---: |
| County native status | 10 | 10 | 20/20 (100%) |
| Both invasive-list statuses | 10 | 10 | 20/20 (100%) |
| Growth habit | 10 | 10 | 20/20 (100%) |
| Mature height | 4 | 3 | 7/20 (35%) |
| Shade tolerance | 4 | 3 | 7/20 (35%) |
| Drought tolerance | 4 | 3 | 7/20 (35%) |
| Growth form | 4 | 3 | 7/20 (35%) |
| Mature width | 0 | 0 | 0/20 (0%) |
| Pollinator value | 0 | 0 | 0/20 (0%) |

The first two alphabetical pages reproduce the feasibility sample documented
before Milestone 4. This convenience sample has limited trait coverage and is
not a county-wide estimate. Shade tolerance is a descriptive field; the API
provides no direct full-sun requirement. Six of the seven available mature
heights exceed 1 m; thirteen heights are missing. No height threshold or
ranking was applied, consistent with deferred P-004.

The records are plausible as a county-native catalogue, based on the accepted
county occurrence and nativity evidence. Illustrative manual cross-checks of
the returned taxa against University of Texas at Austin's Lady Bird Johnson
Wildflower Center provide regional and habitat context. These references were
used for review only; no additional runtime source, fallback or attribute
enrichment was introduced.

- Prairie acacia (`ACAN11`) and meadow garlic (`ALCA3`) were locally native in
  the API but lacked height, shade and drought values. The independent profiles
  show Texas distributions and describe prairie or woodland-edge/open-woodland
  settings; their stated stature and differing light/moisture needs illustrate
  why actual planting conditions matter. [Prairie acacia profile](https://www.wildflower.org/plants/result.php?id_plant=ACAN11),
  [meadow garlic profile](https://www.wildflower.org/plants/result.php?id_plant=ALCA3).
- Boxelder (`ACNE2`, 18.288 m) and red maple (`ACRU`, 20.7264 m) are returned
  as trees. Both independently have documented native ranges reaching East
  Texas. Their size presents a fit question for a constrained planting area.
  The red maple reference also describes low drought tolerance while Rootfast
  reports medium in this sample, so attribute interpretation warrants care.
  [Boxelder profile](https://www.wildflower.org/plants/result.php?id_plant=ACNE2),
  [red maple profile](https://www.wildflower.org/plants/result.php?id_plant=ACRU).
- False indigo bush (`AMFR`, 4.572 m, shrub) has a documented range including
  Texas and occurs in habitats such as open woods and areas near water.
  Its height and growth habit invite a separate assessment of available space.
  [False indigo bush profile](https://www.wildflower.org/plants/result.php?id_plant=AMFR).
- Bushy bluestem (`ANGL2`, 1.92024 m, low drought tolerance) has a documented
  range extending into eastern Texas and is associated with moist, sunny
  habitats, including ditches. Rootfast's high shade-tolerance value should not
  be equated with a light requirement. The site's drainage and actual exposure
  are unmeasured. [Bushy bluestem profile](https://www.wildflower.org/plants/result.php?id_plant=ANGL2).
- Oppositeleaf spotflower variety `ACOPR` has reported height 0.21336 m and low
  drought tolerance; winter and upland bentgrass (`AGHY`, `AGPE`) each report
  1.0668 m and low drought tolerance. These illustrate the range of traits in
  the live API sample. No particular plant's site-specific fit was validated.

The browser displayed county and zone, available growth attributes, explicit
missing values, the advisory about unassessed suitability, and expandable
Census, Rootfast, TDA and TISI provenance. Loading more plants increased the
visible total from ten to twenty, preserved earlier records and kept the next
page available. Because the aerial candidate remains unconfirmed and the
accepted source lacks complete size, light, moisture and wildlife information,
individual planting suitability cannot be established from this pilot.

No implementation defect was reproduced or code change needed. Raw live JSON
was analyzed outside the repository; no raster, signed URL, provider cache or
temporary script was added to the project. Live evidence is recorded here
separately from automated fixtures.

### 2026-12-26 — Milestone 5 integrated frontend and validation

Implementation and validation ran on `milestone5` in the original local project,
with the existing locked dependencies and `UV_CACHE_DIR=/tmp/hellstrip-uv-cache`.
Frontend commands ran inside `frontend/`.

| Command or check | Result | Evidence |
| --- | --- | --- |
| `uv sync --locked --offline` | passed | 70 packages resolved, 68 checked |
| `uv run --no-sync ruff check .` | passed | All checks passed |
| `uv run --no-sync ruff format --check .` | passed | 34 Python files formatted |
| `uv run --no-sync mypy src tests` | passed | No issues in 22 source files |
| `uv run --no-sync pytest` | passed with existing warning | All 77 backend tests passed; Planetary Computer Pydantic deprecation warning |
| `uv run --no-sync npm run lint` | passed | ESLint reported no issues |
| `uv run --no-sync npm run test` | passed | 38 frontend tests passed across 3 test files |
| `uv run --no-sync npm run typecheck` | passed | TypeScript reported no errors |
| `uv run --no-sync npm run build` | passed with existing warning | Main JavaScript 1,319.61 kB (371.81 kB gzip); MapLibre chunk-size warning |
| Browser primary-flow smoke | passed | Actual MapLibre, deterministic API responses, keyboard and pointer selection, detection and plant retries, pagination, provenance and responsive checks; no console warnings or errors |

#### Milestone 5 acceptance evidence

- Imagery metadata links to candidate detection using the submitted bounds and
  year. The integrated result presents the aligned aerial preview, GeoJSON
  polygons, candidate details, and selected-candidate plant recommendations.
- Results identify their submitted bounds and year when draft inputs change.
  Local input errors focus and identify invalid fields. Users can cancel a
  pending search, retry the same request, reset to the pilot bounds, recover
  from an unavailable map or preview, and clear the selected candidate. Loaded
  plant pages remain visible when requesting or retrying a subsequent page.
- All three API endpoints share one request/error parser and contextual error
  presentation, including unreadable and network-failure responses. Provider
  details remain limited to known actionable labels.
- Eight additional frontend tests cover map initialization recovery, malformed
  imagery metadata, invalid-field focus and resetting, retry of submitted
  requests, imagery-to-candidate navigation, cancellation and stale results,
  clearing selection with focus restoration, and pagination in progress.
  Earlier tests continue covering the footprint, layer visibility, plant
  eligibility display, empty results, and source errors.

#### Primary-flow browser smoke

- Used the existing Vite server and a temporary fixture-only page with the
  accepted D-009 coordinate values, two synthetic candidate polygons, a
  georeferenced 96 × 96 synthetic RGB image, and the existing plant fixtures.
  All API requests on the fixture page were intercepted locally. No live
  provider request or raster download was made for Milestone 5.
- At 1366 × 900, verified the imagery metadata and its transition to detection,
  recovery from an intentional detection failure, keyboard selection of
  strip-001, a simulated TDA failure followed by a successful plant retry,
  and pointer selection of strip-002. The preview, orange search boundary,
  green polygons, and purple selection rendered in the real map. The map zoom,
  fit-area and independent layer visibility controls responded as expected.
  The map and native plant panel appeared side by side.
- Verified source expansion and plant pagination through an empty intermediate
  page to three eligible plants from 22 examined fixture taxa. At desktop and
  phone sizes, the plant panel retained candidate-specific context.
- At 390 × 844 and 768 × 900, the map and plant panel stacked with no horizontal
  overflow. At 320 × 640, removed a minimum body width that initially caused
  15 pixels of overflow, then verified the 305-pixel available content width
  equaled the document width. Keyboard activation of the native-plants link
  focused its heading; clearing selection focused the candidate heading.
- The browser console contained no warnings or errors. Removed the temporary
  fixture files and restored the original browser viewport after checking.

Result: Milestone 5 is ready for human review. The prior live provider evidence
remains recorded in checkpoints 2c, 3c and 4c. All changes are limited to the
frontend and project documentation. P-004 remains deferred. Milestone 6 awaits
human acceptance of Milestone 5 and its own implementation authorization.

### 2026-12-27 — Milestone 6 draft annotation validation

The human accepted the three pilot locations, approved direct USDA imagery for
manual annotation and approved precision, recall, F1 and IoU. The authorized
work stops at human review of the individual polygons and evaluation masks.

| Command or check | Result | Evidence |
| --- | --- | --- |
| USDA 2024 reference view, all three D-015 boxes | passed | All three exact mosaic IDs returned bounded RGB images with EPSG:3857 extent and expected dimensions (369 × 387 px for the two 77304 blocks, 169 × 193 px for Woodloch); matching tile names and acquisition date recorded |
| Manual annotation geometry and scope | passed structural validation | 24 GeoJSON features: four draft positives, 13 review windows and seven uncertain masks. All target geometry lies within the evaluated mask at 4× oversampled source resolution. Human interpretation remains pending. |
| Local review page | passed browser check | Actual USDA references with all 24 GeoJSON overlays. Verified positive-strip and review-window highlighting, layer visibility and annotation IDs. The review page is a local artifact outside the repository. |
| `uv sync --locked --offline` | passed | 70 packages resolved, 68 checked |
| `uv run --no-sync ruff check .` | passed | All checks passed |
| `uv run --no-sync ruff format --check .` | passed | 36 Python files formatted |
| `uv run --no-sync mypy src tests` | passed | No issues in 23 source files |
| `uv run --no-sync pytest` | passed with existing warning | All 84 backend tests passed, including seven new ground-truth tests; Planetary Computer Pydantic deprecation warning |
| `uv run --no-sync npm run lint` | passed | ESLint reported no issues |
| `uv run --no-sync npm run test` | passed | 38 frontend tests passed |
| `uv run --no-sync npm run typecheck` | passed | TypeScript reported no errors |
| `uv run --no-sync npm run build` | passed with existing warning | Main JavaScript 1,319.61 kB (371.81 kB gzip); MapLibre chunk-size warning |
| Detector evaluation and accuracy metrics | pending human review | The procedure is documented in `data/ground_truth/README.md`. Accuracy metrics have not been calculated. |

Annotation used direct USDA images locked to source tile IDs and georeferenced
against each server-reported extent. All traces were drawn independently of
detector predictions. The repository contains only small GeoJSON, provenance JSON,
the annotation/readout protocol and deterministic validation tests.

| Block | Draft strips | Review windows | Uncertain areas | Approximate reviewed coverage |
| --- | ---: | ---: | ---: | ---: |
| Lake Day Drive | 3 (LD-S01–03) | 6 | 3 | 27.0% |
| Graystone Hills | 1 (GH-S01) | 4 | 3 | 12.1% |
| Woodloch | 0 | 3 | 1 | 1.8% |

The coverage percentages describe manually delineated and visibly assessable
windows, with uncertainty subtracted. They are not estimates of detector
accuracy. Woodloch's canopy-obscured ground remains largely unscored and cannot
serve as a confirmed block-wide negative. Lake Day's median and visible
residential interiors serve as non-target examples under the current product
scope. Narrow verge boundaries in both 77304 sites are subject to approximately
pixel-scale interpretation error and require human review.

The temporary USDA image previews and review visualization remain outside the
repository. Planetary Computer source imagery was not distributed. The prior
licensing discrepancy remains documented in D-015, while the accepted USDA
reference and source attribution are fixed for the annotations.

Follow-up: human review of the strips, review-area boundaries and uncertain
masks. Once accepted, implement and run the recorded evaluation procedure.
No production code, dependencies, detector thresholds or Milestone 7 work were
changed.

#### Human annotation feedback — draft 0.2

The human identified LD-R03 as the sole planting strip, Woodloch as entirely
vegetated, and Graystone as appearing to lack sidewalks. Reclassified LD-R03
as the only positive, retained its original outline (including the internal
paved path for boundary confirmation), and added a matching scoring window
LD-R07. Removed LD-S01–03 and GH-S01. Replaced Woodloch's earlier masks with
one full-box negative window, WL-R04. Graystone's shaded corridors remain
unscored pending confirmation. The revised dataset has one positive, 11 review
windows and six uncertain masks across the three blocks.

Regenerated the local interactive review page. Ruff lint, formatting and all
84 backend tests (including all seven ground-truth tests) passed. The existing
Planetary Computer deprecation warning remains. The revised geometry still
awaits human confirmation, and no detector performance metrics were calculated.

#### Human annotation feedback — draft 0.3

The human confirmed that LD-R03 excludes its internal paved pedestrian path.
Traced its two vegetated parts as one MultiPolygon, preserving LD-R07 as the
evaluation window so the path is a negative surface. Extended the offline
geometry validation to cover MultiPolygon components. Added Accept, Reject and
Pending controls, optional comments and JSON export to the local review page
for all 18 annotations. Ruff lint, formatting and all 84 tests passed.
The revised labels remain pending review; evaluation has not begun.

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
uv run uvicorn hell_strip_planting.health:app --host 127.0.0.1 --port 8000 --no-access-log
# Or use the project command with the same host and port defaults:
uv run hell-strip-planting
curl http://127.0.0.1:8000/health
curl http://127.0.0.1:8000/openapi.json
curl -X POST http://127.0.0.1:8000/api/imagery/search \
  -H 'Content-Type: application/json' \
  -d '{"bbox":[-95.4115,30.2165,-95.4105,30.2175]}'
curl -X POST http://127.0.0.1:8000/api/areas/search \
  -H 'Content-Type: application/json' \
  -d '{"bbox":[-95.4115,30.2165,-95.4105,30.2175],"year":2024}'
curl 'http://127.0.0.1:8000/api/strips/strip-001/plants?longitude=-95.411&latitude=30.217&limit=10'
uv run ruff check .
uv run ruff format --check .
uv run pytest tests/test_imagery.py
uv run pytest tests/test_detection.py
uv run pytest tests/test_plants.py
uv run pytest tests/test_ground_truth.py
uv run pytest
cd frontend
npm ci
npm run dev
npm run lint
npm run test
npm run typecheck
npm run build
```

Later live-data and evaluation commands must be added only after they exist and
have been verified.

## Demonstration checklist

The integrated frontend is available. Use this checklist for the integrated
demonstration. The Milestone 5 primary-flow fixture smoke is recorded above.

- local services start using documented commands;
- health check succeeds;
- an accepted pilot area inside the search-area cap can be selected;
- oversize areas fail before imagery download;
- imagery search and clipping stay bounded;
- signed imagery URLs are not visible in the frontend;
- candidate polygons render in the map;
- selected polygon details include area, estimated width, and confidence;
- selecting a polygon returns eligible native plants with available attributes
  and provenance from the accepted sources;
- unknown invasive status omits the plant;
- failures produce understandable messages;
- validation passes and limitations are visible.

## Known issues and risks

- The issue draft still describes `requirements.txt` and a `backend/` tree. `Plan.md`
  supersedes that layout. The draft has not been edited.
- P-004 is deferred. P-003 and P-005 are accepted, with any fallback plant-data
  source requiring separate approval. D-005 through D-013 and P-002 are
  accepted; D-006 resolves P-001, and D-009 resolves P-006.
- Live NAIP behavior is verified for the accepted D-009 box. Searches with an
  explicit `year` of 2024 and with no year both returned and clipped item
  `tx_m_3009553_ne_15_060_20241013`. The earlier yearless `no_coverage` result was
  not reproducible through the service, API, or current browser flow, so there is
  no evidence of a catalog-query or item-selection defect to repair. Monitor for a
  recurrence before attributing it to provider behavior. The live D-009 plant
  lookup and browser smoke passed in checkpoint 4c; plant-attribute coverage
  remains limited.
- Woodloch is a human-accepted negative block. Live inspection in 3c and
  Milestone 7 found predominantly trees and shadows; the five detector
  candidates are false positives under the accepted evaluation. Raster-window
  edge effects remain a geometry limitation.
- Ground-truth locations, licensing provenance and annotation method are
  accepted in D-015 and D-016. Dataset version 1.0 and all 18 labels are
  human-accepted; Lake Day and Graystone have partial scoring coverage.
- Milestone 6 measured zero precision, recall, F1 and IoU across the reviewed
  sample, with 1,596 false-positive cells and 3,727 missed target cells. The
  single accepted planting island at Lake Day was entirely missed. This baseline
  only supports exploratory local use. The raster-only detector cannot confirm
  a legal sidewalk. The checkpoint 3a baseline segments NDVI vegetation and filters it by
  area, width, and elongation; it does not yet infer vegetation between impervious
  surfaces. Default thresholds are NDVI 0.2, area 2–2,500 m², width 0.5–15 m, and
  elongation 1.5. Confidence is 70% NDVI strength and 30% elongation, capped from
  0 to 1, and is not a calibrated probability.
- The plant-recommendation endpoint supports Texas county-based eligibility
  screening, with a live-verified frontend panel for D-009. Rootfast provides
  no direct mature-width or pollinator-value fields in the inspected data. The
  API and UI disclose missing attributes and explain that site-specific planting
  suitability is unassessed.
- The TDA regulatory list is published as a PDF. Its reviewed transcription is
  verified against the PDF's SHA-256 digest. If the current PDF changes, plant
  screening returns `502 upstream_failure` at `tda_list` until the transcription
  and digest are reviewed and updated. Changes to the TISI page structure also
  fail closed. An absent name means only that it was absent from the checked
  lists, and scientific-name resolution is limited to the available synonyms.
- Rootfast applies request quotas and a shared daily allowance. A source page
  contains at most 20 taxa and each eligible taxon may require a detail and a
  synonym request. The in-memory cache reduces repeat requests; provider outages
  or rate-limit failures affecting mandatory checks return an upstream error.
- Paused GitHub workflows can still diverge from this harness if they are re-enabled
  without a new decision.
- The production frontend build passes but reports a large-chunk warning because
  MapLibre is bundled with this first UI slice. This is a performance follow-up,
  not a functional or checkpoint-blocking failure.
- Planetary Computer still reports `proprietary` for NAIP even though the USDA
  source describes it as public domain. Resolve the discrepancy before public
  redistribution of the Planetary Computer imagery. Ground truth uses direct
  USDA-authoritative imagery and no raster is committed.
- The API targets single-user localhost operation. There is no user
  authentication, request-rate limiting, or production deployment configuration.
  The clean local audit found no reported dependency vulnerabilities at audit time;
  a public release needs additional operational security, privacy and licensing review.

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
- Marked checkpoint 2a complete. At that review point, checkpoint 2b had not
  started; it was authorized later on 2026-12-07.
- No live imagery request was run; checkpoint 2c still requires checkpoint 2b
  acceptance and an accepted pilot box.

### 2026-12-07 — Checkpoint 2b ready for review

- Recorded D-013 and created a locked npm frontend using the explicitly authorized
  Vite, React, MapLibre, and TypeScript stack.
- Added numeric bounding-box and optional-year inputs that call
  `POST /api/imagery/search`, with client validation and loading, no-coverage,
  invalid-input, and upstream-error states.
- Drew the returned EPSG:4326 footprint on a provider-free MapLibre background and
  displayed item id, acquisition time, source CRS, pixel dimensions, and band
  order. No signed URL or provider detail is displayed.
- Added eight deterministic mocked tests for UI states, request payloads, metadata,
  credential-safe errors, and MapLibre source/layer setup.
- Verified the idle page visually without submitting the form. No drawing plugin,
  external basemap, live Planetary Computer request, raster fixture, backend
  behavior change, or checkpoint 2c work was added.
- Backend validation and frontend install, lint, tests, type-check, and build pass.
  The existing upstream Pydantic warning and a non-failing MapLibre bundle-size
  warning remain recorded above.
- Stopped for human review. Checkpoint 2c still requires checkpoint 2b acceptance
  and an accepted pilot box.

### 2026-12-07 — Year-filter behavior observed during 2b review

- A human-run request for bounds
  `[-95.4115, 30.2165, -95.4105, 30.2175]` with `year: 2024` returned NAIP item
  `tx_m_3009553_ne_15_060_20241013`; the frontend displayed the result when the
  same year was entered.
- The same frontend search with the optional year left blank returned
  `no_coverage`, despite the known 2024 result. This also makes the current
  "Most recent available" placeholder potentially misleading.
- Checkpoint 2c must reproduce both requests and inspect the live catalog query and
  item-selection behavior. If the yearless result is an implementation defect,
  repair it and add a deterministic regression test in 2c. If it is upstream
  behavior, document the limitation and update the UI guidance.
- This observation does not change checkpoint 2b's mocked UI acceptance evidence.
  Checkpoint 2c later reproduced the exact request successfully through the
  service, API, and browser, so no product defect or provider limitation was
  established.

### 2026-12-07 — Checkpoint 2b and pilot box accepted

- Human review accepted the checkpoint 2b implementation and documentation.
- Replaced the oversize D-009 candidate with the tested Woodloch box
  `[-95.4115, 30.2165, -95.4105, 30.2175]` and accepted it for live pilot work.
- Confirmed the accepted box is within D-008 at about 96.194 m by 111.319 m and
  10,708.268 m² under the Milestone 1 measurement contract.
- Resolved P-006 and unblocked checkpoint 2c's pilot-box gate. Checkpoint 2c has
  not started and still requires explicit human authorization.

### 2026-12-07 — Checkpoint 2c ready for review

- Ran live searches and bounded raster clips for the accepted D-009 box with
  `year=2024` and with no year. Both selected
  `tx_m_3009553_ne_15_060_20241013` and produced a 165 × 189 pixel EPSG:26915
  window with red, green, blue, and NIR bands.
- Repeated both requests through `POST /api/imagery/search`; each returned HTTP 200
  with safe metadata and no signed asset URL.
- Completed the browser flow with the year blank. The requested footprint and all
  returned metadata rendered successfully.
- Determined that the earlier yearless `no_coverage` result is not reproducible in
  the current service, API, or UI. No code or UI change was made without evidence
  of a defect or provider limitation.
- Ran all backend and frontend validation successfully. The existing upstream
  Pydantic deprecation and non-failing MapLibre bundle-size warnings remain.
- Did not retain a raster, add dependencies, or begin Milestone 3. Stopped for
  human review.

### 2026-12-07 — Checkpoint 2c accepted

- Human review accepted the checkpoint 2c documentation and live-smoke evidence.
- Marked checkpoint 2c and Milestone 2 complete; checkpoints 2a, 2b, and 2c are
  all accepted.
- Left Milestone 3 unstarted. Checkpoint 3a still requires acceptance of D-007 and
  explicit human authorization.

### 2026-12-07 — Raster-only detector boundary accepted

- Accepted D-007 for Milestone 3.
- Limited detection inputs to clipped raster data; external road, sidewalk,
  parcel, curb, and other vector reference datasets are not authorized.
- Clarified that GeoJSON candidate polygons remain allowed as detector output.
- Unblocked the D-007 gate for checkpoint 3a. Checkpoint 3a has not started and
  still requires explicit human authorization.

### 2026-12-07 — Checkpoint 3a ready for review

- Added a typed, replaceable detector protocol and configurable raster heuristic
  implementation under `src/hell_strip_planting/detection/`.
- Segmented vegetation with red/NIR NDVI, polygonized connected regions in the
  raster CRS, and filtered candidates by projected area, minimum-rotated-rectangle
  width, and elongation.
- Defined confidence as a deterministic 70% NDVI-strength and 30% elongation
  heuristic. It remains explicitly non-probabilistic.
- Transformed accepted polygons to EPSG:4326 and returned them through the existing
  typed GeoJSON contracts.
- Replaced the area-search contract stub with imagery-plus-detector composition
  through injected, replaceable boundaries. Signed imagery URLs remain internal.
- Added 10 deterministic tests using synthetic arrays and test doubles for
  polygon filtering, CRS conversion, projected measurements, confidence, empty and
  degenerate input, configuration validation, and API composition.
- Added no production dependency or external vector reference data, made no live
  request, and did not start checkpoint 3b.
- Backend and unchanged-frontend validation pass. The existing upstream Pydantic
  deprecation and MapLibre bundle-size warnings remain.

### 2026-12-13 — Checkpoint 3a accepted

- Human review accepted the raster-only detector backend and its validation
  evidence, including the network-free area-search API test. Marked 3a complete.
- Checkpoint 3b awaits explicit authorization. Live pilot inspection and the
  detection browser smoke test are scheduled for checkpoint 3c.

### 2026-12-25 — Checkpoint 3b ready for review

- Restored the detection UI in the original project after the earlier temporary
  checkout was cleared and the human created branch `milestone3b`.
- Added a **Find candidate strips** action that sends the submitted bounds and
  optional acquisition year to `POST /api/areas/search`. The imagery search
  remains available as a separate action.
- Drew the returned GeoJSON on the existing provider-free MapLibre map. Map
  selection and keyboard-accessible candidate buttons show area, estimated width,
  and the heuristic confidence score, with an explanation of the raster-only
  limitation. An empty result has its own message.
- Preserved API candidate identifiers in the map's rendered feature properties
  for selection and highlighting.
- Verified both search paths and candidate selection using GeoJSON fixtures and
  mocked requests. All backend and frontend checks passed in the project folder.
  Checkpoint 3c requires 3b review and authorization.

### 2026-12-25 — Checkpoint 3b browser rendering repaired

- Human review revealed a blank map despite a successful five-candidate response.
  Browser logs reported failure to load the MapLibre worker and an attempt to
  apply a filter before its layer existed.
- Configured MapLibre with the worker URL resolved by Vite for both development
  and production builds. Initialized sources and layers when the style loaded,
  then applied the latest candidate selection after its layer existed.
- Strengthened the mocked map test to check worker configuration before map
  construction and reject filters applied to missing layers.
- Visually verified the orange search boundary, green polygons, purple selection,
  and selection clearing using the existing user-run response for D-009. The
  selected strip-003 showed 121.68 m² area, 12.362 m estimated width, and 0.075526
  heuristic confidence. Browser logs were clear after the repair.
- All recorded backend and frontend validation passed. The Pydantic deprecation
  and Vite chunk-size warnings remain. Checkpoint 3b awaits human review, with
  pilot quality inspection reserved for 3c.

### 2026-12-25 — Checkpoint 3c imagery overlay scope

- The human requested actual NAIP imagery beneath the candidate polygons to
  support visual inspection of detector results. Added the bounded RGB preview,
  georeferenced overlay, layer visibility controls, deterministic checks, and
  browser acceptance criteria to `Plan.md`.
- The preview must come from the same clipped raster used for candidate
  detection, preserving acquisition and spatial alignment. Existing data-access,
  credential, dependency, and raster retention constraints still apply.
- Checkpoint 3b remains in review. Checkpoint 3c requires separate implementation
  authorization.

### 2026-12-25 — Checkpoint 3b accepted

- Human review accepted the detection UI and MapLibre rendering repair, including
  the fixture-based validation and verified browser selection.
- Marked checkpoint 3b complete. Milestone 3 remains in progress pending
  checkpoint 3c, which now includes the NAIP imagery preview and candidate overlay
  for the accepted D-009 pilot box.
- Checkpoint 3c awaits explicit implementation authorization.

### 2026-12-25 — Checkpoint 3c preview implemented; live inspection pending

- Added optional `include_preview=true` to `POST /api/areas/search`; callers
  using the existing URL still receive the original GeoJSON response shape.
  Detection and the preview use the same raster fetch.
- Added in-memory RGBA PNG encoding and nearest-neighbor reprojection to
  EPSG:3857 using Rasterio and NumPy. Color channels follow the NAIP RGB band
  names, pixels outside the raster footprint are transparent, and preview
  dimensions are capped at 1,024 pixels per side. Four EPSG:4326 corner
  coordinates, item ID, and acquisition timestamp accompany the image.
- Updated the map to place the raster below the footprint and candidates, retain
  candidate selection, and independently toggle image and polygon visibility.
  The UI handles preview loading, errors, and unavailable previews.
- Known detector limitations remain: NDVI and elongation can also identify
  trees, vegetation next to driveways, medians, landscaped edges, and other
  narrow vegetation patches; shadows and weak vegetation signals can produce
  missed or fragmented detections. Sidewalk and curb identity, planting
  permission, and confidence calibration require further evidence. These are
  expected failure modes, not findings from the uncompleted aerial inspection.
- The existing live D-009 browser request returned five candidates with year
  2024. A separate synthetic browser inspection verified rendering and toggles.
  The running API is still serving the earlier response without preview data.
  The human was asked to restart it. Actual aerial inspection and the small live
  candidate GeoJSON example remain pending before 3c review.

### 2026-12-25 — Checkpoint 3c live inspection ready for review

- After the backend restart, the approved Woodloch search with year 2024
  returned the expected NAIP item and a 169 × 193 pixel RGB preview with five
  candidate polygons. Both the ordinary frontend and temporary inspection page
  displayed the aerial imagery with candidate polygons overlaid.
- Verified independent layer toggles, zooming, list and map selection, purple
  highlighting, and the displayed metrics. The browser console was clear.
- Saved the five original returned polygons and acquisition information in
  `data/pilot/woodloch_2024_candidates.geojson` for inspection. Validated the
  FeatureCollection against the typed contract and compared the captured and
  saved JSON checksums. The example is detector output; it is not ground truth.
- Recorded probable false positives and the absence of confirmed strips in the
  pilot visual inspection above. Ground-truth confirmation and detector
  tuning require further evidence.
- Reran the backend and frontend validation successfully. Removed the temporary
  inspection page, retained no raster files, and stopped for human review.

### 2026-12-25 — Checkpoint 3c accepted

- Human review accepted the NAIP imagery overlay, live pilot findings, candidate
  GeoJSON example, and validation evidence.
- Marked checkpoint 3c and Milestone 3 complete. The accepted detector remains a
  raster-only baseline, with documented false-positive observations and
  unmeasured detection accuracy.
- Milestone 4 remains unstarted. Checkpoint 4a requires acceptance of P-003,
  P-004, and P-005 and explicit implementation authorization.

### 2026-12-25 — Milestone 4 plant-data feasibility assessment

- Human accepted P-003 option 3 and P-005 using both named Texas sources.
  P-004 remains pending review of the following evidence.
- Live read-only query: `GET https://api.rootfast.org/v1/counties/48339/plants?nativity=Native&limit=20`.
  Confirmed Montgomery County, Texas (FIPS 48339), with 683 native taxon records
  reported and 20 returned on the first page. This includes infraspecific taxa.
- Retrieved `GET /v1/plants/{usda_symbol}` for all 20 returned records. All 20
  confirmed county-level native status and a growth habit. Seven returned USDA
  characteristics and 13 returned `characteristics: null`.

| Attribute | Populated in first 20 | Observations |
| --- | ---: | --- |
| County native status | 20/20 | Confirmed in detail records; sample was filtered to native taxa |
| Growth habit | 20/20 | Broad categories, including trees, herbs and grasses |
| Mature height | 7/20 (35%) | `height_mature_ft`, convert feet to metres |
| Light suitability | 7/20 (35%) | `shade_tolerance` was Low, Medium or High; direct full-sun requirements absent |
| Drought tolerance | 7/20 (35%) | `drought_tolerance` available |
| Mature spread / compactness | 0/20 | Seven have growth form, orientation and vegetative spread rate; these do not measure mature width |
| Pollinator value | 0/20 | No direct pollinator-value field in the returned characteristics |

- Records with characteristics: `ACNE2`, `ACRU`, `ACOPR`, `AGHY`, `AGPE`,
  `AMFR`, `ANGL2`. The other 13 had no characteristics. The alphabetical first
  page is a feasibility sample, not a representative county-wide coverage estimate.
- Examples: winter bentgrass (`AGHY`) had height 3.5 ft, medium shade tolerance,
  low drought tolerance and bunch form. Red maple (`ACRU`) had height 68 ft.
  Spotflower variety `ACOPR` had height 0.7 ft, high shade tolerance, low drought
  tolerance and prostrate form. Meadow garlic (`ALCA3`) had no characteristics.
- The [Wildflower Center meadow garlic record](https://www.wildflower.org/plants/result.php?id_plant=ALCA3)
  supplies height, sun preference and nectar-source information missing in
  Rootfast. Its [data-use policy](https://www.wildflower.org/plants-main/image-use-policy)
  permits limited noncommercial automated access with caching, prohibits commercial
  use and bulk harvesting without permission, and offers no public API. It is a
  candidate for further evaluation, not an approved fallback. USDA PLANTS is the
  underlying source of Rootfast characteristics, so switching to it alone may
  not resolve these gaps.
- The two accepted invasive-list pages were inspected, but automated ingestion,
  name matching and validation of their completeness remain to be implemented
  and tested in checkpoint 4a.
- Recommendation: retain Rootfast for county-level nativity. Evaluate a
  complementary source for missing traits, distinguish measured mature width
  from growth-habit proxies, and define missing-value scoring before approving
  P-004. The observed sample does not establish sufficient coverage for the
  proposed five-factor ranking. No implementation checkpoint was started.
- Repository validation passed using the existing synchronized environment and
  a temporary uv cache after the normal cache path was inaccessible. With
  `UV_CACHE_DIR=/tmp/hellstrip-uv-cache`, `uv run --no-sync ruff check .` passed,
  `uv run --no-sync ruff format --check .` found 28 formatted files, and
  `uv run --no-sync pytest` passed all 47 tests with the existing Planetary
  Computer Pydantic deprecation warning.

### 2026-12-25 — Milestone 4 ranking deferred

- After reviewing the feasibility assessment, the human deferred P-004 ranking
  weights. Milestone 4 will return an alphabetical list of eligible native plants
  with available attributes, explicit missing information and source provenance.
- Updated `Plan.md` and `Prompt.md` to reflect the revised outcome, acceptance
  criteria, tests and UI requirements. The existing ranking-oriented API contract
  and examples will be aligned during checkpoint 4a.
- P-003 and P-005 remain accepted. No fallback source has been approved. Checkpoint
  4a no longer requires a ranking decision and awaits explicit authorization.
- Repository validation passed using the temporary uv cache and `uv run --no-sync`:
  Ruff lint passed, all 28 Python files were formatted, and all 47 tests passed
  with the existing Planetary Computer Pydantic deprecation warning.

### 2026-12-25 — Checkpoint 4a plant backend ready for review

- Human authorized checkpoint 4a on `milestone4`, accepting the US Census
  Geocoder for county identification (D-014) and retaining the accepted plant
  and invasive-species sources. Ranking remains deferred; dependencies are unchanged.
- Added typed, replaceable county, Rootfast and invasive-list clients under
  `src/hell_strip_planting/plants/`. The service resolves the selected coordinates
  through the Census Geocoder, checks exact Texas county nativity in both the
  Rootfast county listing and plant detail, and checks scientific names and
  available synonyms against the two invasive lists. Conflicting or unknown
  native status and unresolved identity are omitted. Genus-wide listings match
  every species in that genus. Infraspecific listings are conservatively checked
  at species level, which can omit taxa whose status differs by variety.
- Replaced the `GET /api/strips/{strip_id}/plants` stub. The API requires explicit
  EPSG:4326 `longitude` and `latitude` query coordinates because strip IDs are
  local to each area-search result, not persistent location identifiers. It
  supports `offset` and `limit` (1–20, default 10). `source_total` counts native
  taxon records before screening and `next_offset` advances by the number of
  examined records even if all are omitted. Results are alphabetical by
  scientific name and include descriptive attributes, missing fields, counts of
  omitted records and source provenance. The county-centroid hardiness zone is
  optional context and is not used to screen plants.
- Converts available mature height from feet to metres. Growth habit, growth
  form, shade tolerance and drought tolerance are reported as provided. Mature
  width and pollinator value are nullable because no direct approved-source
  values were identified. Missing descriptive attributes do not exclude an
  otherwise eligible plant; the API does not calculate scores or weights.
- The [TDA official list page](https://texasagriculture.gov/Regulatory-Programs/Plant-Quality/Noxious-and-Invasive-Plants)
  links to a two-page PDF, Figure 4 TAC §19.300(a). Inspected the exact PDF and
  transcribed its 28 unique botanical names (32 rows including duplicates) into
  `src/hell_strip_planting/plants/tda_list.json`, with source reference, review
  date and SHA-256 digest. At runtime the adapter follows the current official
  link and checks the PDF bytes against that digest before using the transcription.
  A changed PDF, failed download or invalid transcription fails closed. To
  refresh, review both pages of the new official PDF, update the unique botanical
  names, source URL, review date and digest together, and rerun the fixture tests.
  The PDF itself is not committed and no PDF runtime dependency was added.
- The [TISI published index](https://tsusinvasives.org/database/invasive-plants.html)
  is parsed from its invasive plant section using the standard-library HTML
  parser, with section completion and scientific-name validation. Each successful
  plant result records both source URLs, the list revision digests and the
  `not_listed` outcome. This indicates absence from the checked lists, not an
  independent determination that the species can never be invasive.
- Provider requests have a 10-second timeout and an 8 MiB response-size cap.
  Up to 512 successfully parsed HTTP responses are cached in memory for one
  hour, keyed by URL; expired results and failures are not reused. Concurrent
  requests share the cache. Census lookup failures, malformed required data or
  unavailable mandatory list checks produce the shared `502 upstream_failure`
  response with a source stage. Locations outside Texas or without a uniquely
  identified county return `404 no_coverage`. Missing hardiness information
  is disclosed without excluding plants.
- Updated the typed response and OpenAPI examples, the API contract tests, and
  the user-facing README with a curl example and pagination semantics. The
  frontend remains unchanged. Recorded validation above: 76 backend tests and
  17 existing frontend tests passed; lint, format, mypy, frontend type-check and
  build also passed. No live plant recommendation run was claimed. Stopped for
  human review of 4a before starting 4b.

### 2026-12-25 — Checkpoint 4a TDA lookup follow-up

- Human testing returned the shared `502 upstream_failure` with stage `tda_list`.
  A direct adapter probe in the task environment failed DNS resolution of the
  official TDA host, so the exact cause of the user-run request remains unverified.
- Fixed URL encoding for published PDF links containing spaces and non-ASCII
  characters. Added safe TDA failure reasons distinguishing the listing page,
  link format, PDF download, changed or invalid PDF, and local snapshot errors.
  The checksum and eligibility checks remain enforced.
- Added a regression test for the published PDF filename format. With the
  temporary uv cache, Ruff lint and formatting passed, mypy passed and all 77
  backend tests passed (30 plant tests). The existing deprecation warning remains.
  Human retest after restarting the backend is pending.

### 2026-12-26 — Checkpoint 4a user-run API retest passed

- Human reran the Swagger UI plant request and reported HTTP 200 after the TDA
  link-encoding fix. Validated the supplied JSON against `PlantRecommendationsResponse`.
- Confirmed Montgomery County (FIPS 48339), county-centroid hardiness zone 9a,
  683 source taxa, 10 alphabetically ordered eligible results, offset 0 and
  next offset 10. All ten records contained native-status, synonym and both
  invasive-list check outcomes. The TDA revision matched the reviewed PDF digest.
- Six records lacked height, shade tolerance, drought tolerance and growth form;
  all ten lacked mature width and pollinator value. Each missing-attribute list
  matched the null values returned. No taxa were omitted in this sample.
- This resolves the observed TDA lookup failure for the tested request. Formal
  checkpoint 4a acceptance and the checkpoint 4b/4c work remain pending.

### 2026-12-26 — Checkpoint 4a accepted

- Human accepted checkpoint 4a after reviewing the implementation and successful
  live Swagger API retest. The latest backend validation passed all 77 tests,
  including 30 plant tests.
- Marked checkpoint 4a complete. Milestone 4 continues with checkpoint 4b,
  awaiting explicit authorization. Weighted ranking remains deferred and the
  formal live browser smoke remains scoped to checkpoint 4c.

### 2026-12-26 — Checkpoint 4b recommendation UI ready for review

- Human authorized checkpoint 4b on `milestone4b` with the existing frontend
  stack and accepted backend API. No dependencies or ranking logic were added.
- Added `frontend/src/PlantRecommendations.tsx` and integrated it into
  `DetectionResult.tsx`. Selecting a candidate by map or list loads eligible
  plants from `GET /api/strips/{strip_id}/plants`. `candidateLocation.ts` computes
  an interior longitude/latitude from a horizontal scanline, including for
  concave polygons and polygons with holes, so each lookup uses the selected
  candidate's location. A degenerate polygon without an interior point produces
  a visible location error.
- Added typed response fields and a GET client in `api.ts`, sharing structured
  API error decoding with the existing imagery and detection clients. The panel
  cancels outstanding requests and ignores stale completions when a candidate is
  changed, cleared or a new area search is submitted. Existing map controls,
  imagery preview and selection metrics are preserved.
- The panel displays county and approximate hardiness zone, scientific and common
  names, available plant attributes, explicit missing values, and expandable
  source provenance. It explains the limits of location-based eligibility.
  Results follow the backend's alphabetical order with no suitability scores.
- Added `Load more plants` using the returned `next_offset`. Screened-out pages
  retain prior results and still permit further requests; the final page removes
  the pagination control. The panel distinguishes an empty completed catalogue,
  partial source data, absent location coverage and upstream errors. A failed
  subsequent page preserves earlier plants and allows retry at the same offset.
- Added frontend fixtures and 13 new tests in the existing App test suite and
  `candidateLocation.test.ts`. They cover candidate-specific coordinates, loading,
  attributes, provenance, missing data, empty and partial pages, pagination,
  upstream failures, retry, stale results and selection reset. Tests use mocked
  responses with no network dependency.
- Browser verification used a temporary fixture-only page served by the existing
  Vite server. It rendered the actual map and a synthetic 96 × 96 RGB preview,
  two candidates and the plant panel. Verified polygon selection, two initial
  plants, source expansion, continuation through an empty intermediate page and
  the final three-plant list, a simulated TDA failure and successful retry, and
  clearing selection. The browser console was clear. Removed the temporary
  fixture page and script after verification.
- Updated `README.md` with the product usage for selecting candidates and
  exploring plants. All required backend and frontend validation passed,
  including 77 backend and 30 frontend tests. Recorded validation above and
  stopped for human review. Live provider and end-to-end smoke verification are
  reserved for checkpoint 4c.

### 2026-12-26 — Checkpoint 4b accepted

- Human tested and accepted the recommendation UI. Recorded completion of
  checkpoint 4b, including the selected-candidate plant panel, pagination,
  displayed attributes and provenance, and error handling.
- The automated validation and browser fixture evidence above remain recorded.
  Checkpoint 4c awaits explicit authorization for formal live pilot verification.

### 2026-12-26 — Checkpoint 4c live pilot ready for review

- Human authorized checkpoint 4c on `milestone4c`. Used the accepted D-009 box,
  2024 imagery year and selected strip-003 to verify live plant recommendations.
- Two live API pages returned 20 eligible taxa, and a fresh-cache service call
  confirmed the exact first-page response through all four accepted providers.
  The live browser displayed the aerial preview, selected polygon, source
  provenance, missing attributes and pagination.
- Recorded eligibility checks, source revisions, attribute coverage, and
  qualitative regional and site-fit observations in the validation entry above.
  The sample reinforces the deferred ranking decision and the need to inspect
  actual planting conditions. No additional provider or dependency was added.
- All 77 backend and 30 frontend tests, lint, formatting, type checks and the
  frontend build passed. No implementation changes were necessary. Stopped for
  human review of checkpoint 4c; Milestone 5 has not started.

### 2026-12-26 — Checkpoint 4c and Milestone 4 accepted

- Human accepted checkpoint 4c after review of the live D-009 API and browser
  smoke, eligibility and attribute audit, plausibility findings, and validation.
- Marked checkpoint 4c and Milestone 4 complete. P-004 remains deferred.
  Milestone 5 awaits explicit implementation authorization.

### 2026-12-26 — Milestone 5 ready for review

- Human authorized the integrated UI and UX scope on `milestone5` using existing
  dependencies. Reorganized the search form and integrated map and plant
  workspace. Added search recovery, shared errors, accessible map controls,
  keyboard focus and responsive layout.
- Completed the primary-flow browser smoke using deterministic fixture
  responses and actual MapLibre rendering. All 77 backend and 38 frontend tests,
  lint, formatting, type checks and the production frontend build passed.
- Updated the user-facing README, marked Plan status as awaiting review, and
  recorded acceptance evidence and existing warnings above. Stopped for human
  review of Milestone 5. Milestone 6 has not started.

### 2026-12-26 — Milestone 5 accepted

- Human tested and accepted the integrated frontend and UX improvements.
- Marked Milestone 5 complete in the plan and status table. Validation and
  browser evidence remain recorded above. Milestone 6 awaits its human gates
  and explicit implementation authorization.

### 2026-12-27 — Milestone 6 pilot and annotation gate

- Human approved Lake Day Drive, Graystone Hills Drive and D-009 Woodloch; the
  direct USDA annotation reference; manual annotations; precision, recall, F1,
  and Intersection over Union; and the existing dependencies. Recorded D-015
  and D-016 as accepted.
- Created three draft GeoJSON collections and their provenance manifest and
  protocol under `data/ground_truth/`. The draft has four provisional strip
  polygons, 13 review windows and seven uncertain masks. Every feature is
  marked pending human review. The live detector was not run against these
  annotations and its predictions did not inform their geometry.
- Added seven deterministic dataset tests. All 84 backend tests, 38 frontend
  tests, lint, formatting, type checks, and production frontend build passed.
  Browser-verified the local annotation review aid. Ground-truth geometry
  review is the next gate; the evaluation and Milestone 7 have not started.

### 2026-12-27 — Milestone 6 human annotation acceptance and evaluation

Human returned dataset 0.3 review JSON with all 18 decisions accepted and no comments.
Recorded the exact review file, marked the geometry accepted and versioned the
dataset 1.0. Used the unchanged default detector with the three approved bounded
2024 Planetary Computer items; verified exact item IDs and saved safe prediction
GeoJSON. Rasterized the reviewed masks and candidates on a shared 0.6 m EPSG:26915
grid per site. The aggregate was TP 0, FP 1,596, FN 3,727 cells, with precision,
recall, F1 and IoU all zero. Lake Day's sole accepted island was entirely missed.
Graystone and Woodloch have no positive labels, making their recall undefined.
Detailed per-block results and reproduction command are in data/ground_truth/README.md.
No detector thresholds or production dependencies changed. Awaiting human review
of the completed evaluation.

Validation: `uv run --no-sync ruff check .` and
`uv run --no-sync ruff format --check .` passed (38 files).
`uv run --no-sync mypy src tests` passed (25 files), and
`uv run --no-sync pytest` passed (86 tests). Frontend
`npm run lint`, `npm run test` (38 tests), `npm run typecheck` and
`npm run build` all passed through the existing uv environment.
The existing Planetary Computer deprecation and Vite bundle warnings remain.
Rerunning `uv run python -m hell_strip_planting.evaluation data/ground_truth data/ground_truth/predictions`
produced a byte-identical copy of the saved evaluation JSON.

### Milestone 6 accepted

- Human accepted the completed ground-truth dataset and baseline evaluation.
  Marked Milestone 6 complete. Milestone 7 awaits explicit authorization.

### 2026-12-27 — Milestone 7 local integrated review

The human authorized the final integrated review on `milestone7` using existing
dependencies. The review assesses an exploratory localhost prototype. The
accepted Milestone 6 evaluation remains the accuracy baseline. The detector
thresholds, provider choices, plant ranking and dependency lockfiles were not changed.

#### Clean installation and validation

A fresh temporary directory was populated from the committed Milestone 6 tree
plus the reviewed Milestone 7 edits, without copying the original virtual
environment, node_modules, or caches into it. A locked offline install initially
needed a missing Rasterio wheel; the regular locked install retrieved the exact
dependency versions successfully. The isolated applications ran on localhost
ports 8001 and 5174 for live verification (the temporary Vite proxy used 8001).
The repository's documented defaults remain ports 8000 and 5173.

| Check | Result | Evidence |
| --- | --- | --- |
| `uv sync --locked` | passed | Fresh Python 3.14.6 environment; 70 resolved, 68 installed |
| `npm ci --no-audit --no-fund` | passed | Fresh Node v26.14.0 install, 248 packages; npm noted an optional fsevents lifecycle-script policy warning |
| `uv run --no-sync ruff check .` | passed | All checks passed |
| `uv run --no-sync ruff format --check .` | passed | 38 Python files formatted |
| `uv run --no-sync mypy src tests` | passed | 25 source files checked |
| `uv run --no-sync pytest` | passed | 89 backend tests, including three local security/privacy regression tests; existing Planetary Computer Pydantic warning |
| `npm run lint` | passed | ESLint reported no issues |
| `npm run test` | passed | 38 frontend tests |
| `npm run typecheck` | passed | TypeScript reported no errors |
| `npm run build` | passed | Main JavaScript 1,319.77 kB (371.87 kB gzip); existing MapLibre chunk-size warning |
| `uv run python -m hell_strip_planting.evaluation data/ground_truth data/ground_truth/predictions` | passed | Output byte-identical to the accepted saved evaluation |
| Live workflow | passed | See below |

#### Integrated live workflow

The fresh backend and actual frontend ran against the three accepted 2024 NAIP
pilot boxes. No upstream calls were made by the deterministic test suite.

| Approved pilot | NAIP item | Returned candidates |
| --- | --- | ---: |
| Woodloch (D-009) | `tx_m_3009553_ne_15_060_20241013` | 5 |
| Lake Day Drive | `tx_m_3009545_sw_15_060_20241013` | 97 |
| Graystone Hills | `tx_m_3009545_nw_15_060_20241013` | 68 |

- Woodloch metadata returned EPSG:26915, RGB/NIR band order, 165 × 189
  clipped pixels, and acquisition October 13, 2024 at 16:00 UTC. The browser
  then launched candidate detection from the same submitted bounds and year.
  Its aerial preview was 169 × 193 px. All five candidates were returned.
- Keyboard selection of strip-003 highlighted the polygon and displayed
  121.68 m², 12.362 m width and heuristic confidence 0.075526. The candidate
  is an accepted false-positive example, but its location-based plant
  lookup demonstrates the integration independently of detection accuracy.
- The fresh plant lookup showed Montgomery County, TX, approximate hardiness
  zone 9a, 10 eligible records of 683 source taxa. A second page increased
  the total to 20 while retaining previous results. Source expansion showed
  the USDA/Rootfast record, synonym check and both Texas invasive-list
  outcomes (TDA and TISI source hashes matched the checkpoint 4c hashes).
  The missing-attribute and site-suitability notices were visible. A separate
  direct HTTP check returned 10 native eligible records with both list
  screening outcomes on every record.
- Lake Day and Graystone returned the expected 369 × 387 px previews and
  candidate counts, reproducing the previously accepted baseline. A live
  oversize request returned HTTP 422 with the structured cap error before
  the service boundary. The browser showed local invalid-input feedback,
  focus restoration, selection, layer controls and responsive results.
- The actual browser's error/warning console was clear throughout the live
  smoke. No raw imagery, signed URL, provider credentials or temporary
  validation environment was added to the repository.

#### Security and privacy review

- The documented server binds to IPv4 loopback. Added accepted Host values
  `127.0.0.1` and `localhost` to prevent arbitrary names from reaching the API
  through DNS rebinding. A live arbitrary Host request returned 400; localhost
  health returned 200. Local contract tests use the actual permitted Host.
- Search and plant API responses now include `Cache-Control: no-store` to
  limit caching of selected locations and imagery. Verified on live HTTP 200
  imagery/plant responses and the 422 error. Default application access logs
  are disabled, since plant coordinate queries otherwise appear in access
  logs. The explicit uvicorn command documents the same setting.
- The frontend sends search bounds and optional year to its local API, which
  queries Planetary Computer and signs assets server-side. Only clipped
  pixels, coordinates, safe metadata and candidate GeoJSON reach the browser.
  Verified live detection output contained no asset URL or token; tests cover
  sanitized errors and imagery metadata. Bounding and plant-page limits
  are enforced before processing; plant HTTP requests use fixed source URLs,
  encoded parameters, timeouts and response-size limits.
- Selecting a candidate sends its coordinates to the Census Geocoder for
  county lookup; Rootfast receives county and plant identifiers. The two
  invasive-list requests use their public source locations. The frontend
  provides this location disclosure and README describes the data flow.
  The app has no account, tracker, analytics or persistent application database;
  provider responses are held in a bounded process-local cache (512 entries,
  one-hour TTL). External services may have their own retention and logging.
  The browser's optional API documentation uses the framework's external
  Swagger assets if opened; normal application rendering uses bundled assets.
- External source links are restricted to HTTP(S) and use noreferrer; React
  renders provider values as text. The tracked-file inventory contained no
  .env files, keys, certificates, or raster images. The previous signed-URL
  regression tests passed. This was a local threat review and focused regression
  check, not a penetration test or complete historical Git secret scan.
- Residual public-release concerns include authentication, rate limiting,
  operational logging and retention, cross-origin request abuse, downstream
  limits, HTTPS, and a production deployment policy. Host validation reduces
  local DNS-rebinding risk but is not an authorization mechanism.

#### Dependency and software-license review

- Queried the [OSV batch advisory API](https://google.github.io/osv.dev/post-v1-querybatch/)
  for all 69 registry package/version entries in uv.lock. No known advisory
  IDs were returned. Ran npm audit against the locked frontend dependency
  graph (274 entries reported, including dev/optional); zero vulnerabilities
  at all severities. Neither scan guarantees absence of vulnerabilities,
  including vulnerabilities in native libraries bundled in wheels.
- Reviewed installed Python metadata and frontend lockfile license fields.
  The repository uses MIT; direct Python libraries declare MIT, BSD-3-Clause
  or Apache-2.0, with NumPy additionally listing bundled component licenses.
  React and React DOM declare MIT; MapLibre declares BSD-3-Clause.
  Other metadata includes MPL-2.0 (certifi, pathspec and development
  lightningcss), PSF-2.0 (typing extensions), ISC, BSD-2-Clause, BlueOak-1.0.0
  and CC-BY-4.0 (development caniuse-lite). The frontend lock has license
  metadata for all entries. These metadata checks support local use; a
  packaged binary distribution would require a third-party notice inventory
  including native bundled components and review of redistribution obligations.

#### Data-license review

| Source | Finding and treatment |
| --- | --- |
| [USDA NAIP](https://catalog.data.gov/dataset/national-agriculture-imagery-program-naip-imagery) | USDA identifies the original imagery as public-domain data. Its requested attribution is recorded in README and the evaluation dataset. |
| [Planetary Computer NAIP](https://planetarycomputer.microsoft.com/api/stac/v1/collections/naip) | Live catalog continues to declare `proprietary`. D-015 established direct USDA imagery as the annotation source. Use Planetary Computer for local inspection; resolve the discrepancy before public redistribution of its imagery. |
| [Rootfast documentation](https://rootfast.org/docs/) | Provider declares merged data CC0, USDA PLANTS and hardiness source records public domain, and taxonomic source GBIF CC0. Individually licensed photographs are excluded from the app and API output. Available attribute and source references are shown. |
| [US Census Geocoder](https://www.census.gov/programs-surveys/geography/technical-documentation/complete-technical-documentation/census-geocoder.html) | Public geographic lookup service used for county name/FIPS. The app credits the service, sends coordinates only as needed, and does not redistribute Census boundary datasets. |
| [Texas Department of Agriculture](https://texasagriculture.gov/Regulatory-Programs/Plant-Quality/Noxious-and-Invasive-Plants) | The published regulatory list is attached to 4 TAC §19.300(a). The application uses a reviewed scientific-name transcription with its source and digest; the source PDF is not committed. Changes require review before recommendations can pass screening. |
| [Texas Invasive Species Institute](https://tsusinvasives.org/database/invasive-plants.html) | Public list of invasive plants. No broad reuse license was established; the app extracts scientific names for runtime factual screening and links to the source rather than republishing species descriptions, photos or a downloaded page. |

The annotations are human-reviewed geometry from direct USDA reference imagery,
and the baseline prediction captures include only geometry, numeric properties
and safe provenance. No other data source or provider was selected. Public
redistribution decisions remain separate from this local prototype review.

#### Accessibility review

Manual checks used the [WCAG 2.2 contrast minimum](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum)
and [non-text contrast](https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast)
criteria as references. The existing page uses native labels, controls, headings,
live status/error regions and a keyboard-accessible candidate list.

- In the live browser, invalid longitude input focused the field, set
  aria-invalid and announced the error. Keyboard activation submitted the
  search, selected strip-003 and advanced plant pagination. View native plants
  focused its heading; clearing selection returned focus to the candidate
  heading. Map layer and fit controls worked. The accessibility tree exposed
  labelled inputs, toggle states, status, selected-strip and plant content.
- At 1366 × 900, the map and plant panel were side-by-side. At 390 × 844
  and 320 × 640, the content stacked and the actual document width matched
  the available width (375 px and 305 px). No horizontal overflow. The
  focused plant heading had a visible outline on the narrower layout.
- Improved the small orange metadata text contrast from approximately 3.80:1
  to 6.15:1 on the light surface. Input and secondary-control boundaries now
  have approximately 3.76:1 against the white surface and 3.64:1 against
  the cream surface, compared with approximately 1.53:1 for the old input
  border. Existing main form text and focus indicators have stronger contrast;
  reduced-motion styling and native form controls were kept.
- Candidate identifiers and selected details provide an alternative to map
  colour and pointer-only selection. Map graphics can still be difficult to
  interpret on complex aerial imagery. This was a focused manual keyboard,
  browser accessibility-tree, reflow and contrast review. It does not establish
  full WCAG compliance or cover every assistive technology.

#### Final local review gate

The integrated flow works on all three accepted pilot boxes; Woodloch completed
the entire live imagery, detection and recommendation flow, including pagination.
All clean-environment technical checks passed. The detector's zero-overlap
results in Milestone 6 remain a material limitation: a user must independently
verify candidate locations. Public release should remain separate from this
local exploratory prototype review, with detection quality, data-license and
operational safeguards addressed first.

Updated README with user-facing limitations, local privacy and attribution
information. Marked the integrated review ready for human review in Plan and
Documentation. No dependency, detector, ranking, workflow, deployment or release
changes were made. The next action is the human's final review.

### 2026-12-27 — Milestone 7 accepted

- Human approved the integrated local prototype review and the Milestone 7
  changes. Marked Milestone 7 complete. All milestones in the current plan
  are accepted; the documented accuracy, licensing and public-release
  limitations remain. This acceptance authorizes the repository merge.
