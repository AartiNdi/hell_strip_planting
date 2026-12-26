# Hell Strip Identifier — Project Specification

## Scope of this harness

`Prompt.md`, `Plan.md`, `Implement.md`, and `Documentation.md` apply only inside the
`hell-strip-planting` repository. They do not apply to any other workspace.

This file defines the stable product target. `Plan.md` breaks it into milestones
and review checkpoints. `Implement.md` defines how Codex executes the work.
`Documentation.md` records observed progress and decisions. It is evidence, not
permission.

`Plan.md` order wins over `github-issues-draft.md` and over GitHub issue numbers.
Issues are a backlog. They are not authorization to implement.

## Purpose

Build a US-first application that identifies likely hell strips—the narrow planting
areas between sidewalks and streets—from aerial imagery and recommends locally
appropriate native plants. Begin with NAIP imagery and Texas pilot locations while
keeping imagery and plant-data integrations replaceable for future geographic
coverage.

## Goals

- Accept a user-selected bounding box that stays inside the search-area cap below.
- Find suitable NAIP imagery through Microsoft Planetary Computer.
- Detect candidate hell-strip polygons and return GeoJSON in EPSG:4326.
- Recommend native plants for the location and display available attributes to
  help users assess suitability for the constrained planting area.
- Display candidate polygons and plant recommendations in the accepted Vite,
  React, and MapLibre UI beginning at checkpoint 2b.
- Keep imagery, detection, and plant-data components modular and replaceable.
- Establish a small ground-truth dataset and a repeatable evaluation method.

## Non-goals

- Production-scale nationwide processing in the first implementation.
- Downloading or storing full NAIP tiles when a small clipped window is sufficient.
- Training a large custom segmentation model before a baseline is measured.
- Using road, sidewalk, parcel, or other vector layers, including OpenStreetMap, in
  the baseline detector.
- Guaranteeing property boundaries, legal right-of-way, or planting permission.
- Recommending invasive species, inventing an invasive-species list, or claiming
  professional horticultural advice.
- Inventing ranking weights, or replacing the accepted Vite, React, MapLibre, or
  FastAPI choices without a new decision.
- Building global imagery coverage during the US/NAIP pilot.
- Deploying production infrastructure without a separately approved milestone.
- Using GitHub agentic workflows as the implementation path while they are paused.

## Search-area cap

Reject an area search before any imagery lookup or download when either is true:

- the longer side of the bounding box exceeds 500 m, or
- the box area exceeds 0.25 km².

Measure the cap in a documented projected CRS, not by treating degrees as meters.
Return a stable client error for an oversize or invalid box. A candidate Texas box
in `Documentation.md` is not approval to run a live search.

## Users and primary flow

The initial user is a homeowner, gardener, planner, or community group exploring a
small US neighborhood area.

1. The user opens the map and selects a small area.
2. The frontend submits the area to the backend.
3. The backend rejects oversize bounds, then locates and clips recent imagery.
4. The detector returns candidate hell-strip polygons with useful metadata.
5. The user selects a candidate strip.
6. The application returns eligible native plants for that location, with available
   attributes and provenance.

## Functional requirements

### Imagery

- Search the Planetary Computer STAC catalog's `naip` collection by bounding box
  and optional year.
- Select recent suitable items, sign asset URLs, and clip only the requested area.
- Enforce the search-area cap before signing or downloading.
- Handle no coverage, invalid bounds, upstream failures, and signing failures.
- Hide NAIP-specific behavior behind an imagery interface.
- Never send signed asset URLs to the frontend.

### Detection

- The baseline is raster-only. It may use spectral and geometric heuristics on the
  clipped image, including NIR/NDVI when those bands exist.
- "Between impervious surfaces" means an image heuristic only. It is not a verified
  sidewalk-to-curb relationship and must be described that way in the UI and docs.
- Do not add a road, sidewalk, or parcel data source in the baseline milestone.
- Produce candidate polygons with:
  - `area_m2`, measured in a documented projected CRS;
  - `estimated_width_m`, the short side of the minimum rotated rectangle in that
    same projected CRS;
  - `confidence`, a documented heuristic in the closed interval from 0 to 1, not a
    calibrated probability.
- Make geometry thresholds configurable.
- Transform output geometries to EPSG:4326.
- Preserve a clean replacement boundary for a future ML detector.

### Plant recommendations

- Resolve the selected location's county through the US Census Geocoder and
  include the county-level hardiness zone where available. The initial plant
  recommendation coverage is Texas, matching the accepted invasive-species lists.
- Query Rootfast through a thin client interface. Use only a separately
  human-approved fallback when required plant attributes are missing.
- Return eligible plants alphabetically by scientific name. Weighted suitability
  ranking is deferred under P-004.
- Do not hardcode an invasive-species list. Exclude plants listed by either the
  Texas Department of Agriculture or the Texas Invasive Species Institute, using
  the accepted sources in `Documentation.md`.
- When invasive status or native status is unknown, fail closed: omit the plant and
  record the missing field.
- Document plant attributes, missing-data behavior, and caching. Missing optional
  attributes do not exclude an otherwise eligible plant.
- Results must include provenance, available plant attributes and explicit missing
  information to help users assess suitability.

### API

- Provide a health endpoint.
- Accept area-search requests and return a consistent GeoJSON FeatureCollection.
- Return plant recommendations for a selected strip or location.
- Use one consistent error shape for invalid input, oversize bounds, no coverage,
  and upstream failure.
- Use FastAPI with Uvicorn. Milestone 0 provides `GET /health`; Milestone 1 adds
  typed request and response contracts plus checked examples to the same app and
  publishes them through OpenAPI.

### Frontend

- Do not create a frontend directory until the toolchain gate is accepted.
- After that gate, display a basemap and candidate GeoJSON polygons.
- Allow a user to select or draw a search area inside the search-area cap.
- Distinguish selected and unselected strips.
- Display plant recommendations for the selected strip.
- Show loading, empty, and error states without exposing signed imagery credentials.

### Evaluation

- Maintain small, reviewed ground-truth GeoJSON samples for representative pilot
  blocks.
- Document visual checks and, when data permits, simple precision/recall metrics.
- Record known failure modes such as trees, driveways, medians, shadows, weak
  sidewalk visibility, and the raster-only detector's inability to confirm a legal
  sidewalk.

## Architecture constraints

- Preserve the existing uv-based Python project. Manage Python dependencies through
  `pyproject.toml` and `uv`, not `requirements.txt` or bare `pip`.
- Follow the target layout in `Plan.md`. Do not create a parallel `backend/`, `ml/`,
  or `infra/` tree, and do not create `frontend/` in Milestone 0.
- Place Python source under `src/hell_strip_planting/` and tests under `tests/`.
- Keep frontend, imagery, detection, and plant-data responsibilities separated
  without forcing premature services or abstractions.
- Use typed public Python functions.
- Keep external services behind thin interfaces suitable for test doubles.
- Do not add production dependencies without human approval.
- FastAPI and Uvicorn are the only production dependencies approved for Milestone
  0. Add them through uv and review both `pyproject.toml` and `uv.lock`; any other
  production dependency still requires human approval.
- Do not edit secrets, `.env*`, or credentials.
- GitHub agentic workflows under `.github/workflows/` stay paused. Do not enable
  them, trigger them, or treat an `agent-ready` label as permission to implement.

## Quality constraints

- Each milestone, and each checkpoint inside a milestone, must be reviewable and
  independently verifiable.
- Deterministic tests must not require live external services.
- Deterministic fixtures are small recorded JSON and synthetic in-memory arrays.
  Do not commit GeoTIFF fixtures. Do not commit a sample image larger than 1 MB.
  Any exception must be approved and recorded in `Documentation.md` first.
- Live-data smoke tests must be explicit, small, inside an approved pilot box, and
  safe to rerun.
- Geospatial code must document coordinate reference systems and transformations.
- Large binary imagery and generated artifacts must not be committed accidentally.
- Accessibility, clear error states, and basic responsive behavior are required for
  user-facing UI.

## Required deliverables

- Documented repository and development setup.
- Backend API, schemas, and health check.
- NAIP STAC search and clipped imagery service.
- Baseline hell-strip detector returning GeoJSON.
- Native-plant recommendation service.
- Interactive map UI.
- Tests for core contracts, geometry behavior, and plant eligibility.
- Pilot ground-truth data and evaluation notes.
- Current operating documentation in `Documentation.md`.

## Done when

The project target is complete when:

- All milestones in `Plan.md` are marked complete with recorded evidence.
- A user can run the documented local stack and complete the primary flow for a
  small approved pilot area.
- API responses and detector output conform to the documented schemas.
- Plant results are locally native, checked against the accepted invasive-species
  sources, and accompanied by available attributes for assessing suitability.
- Required lint, formatting, and test commands pass.
- Frontend build and checks pass once the frontend exists.
- Known limitations and remaining risks are recorded in `Documentation.md`.
- A human has reviewed the final diff and demonstration. Agents do not self-approve
  or merge the project.
