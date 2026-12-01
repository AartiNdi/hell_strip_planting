# First Set of GitHub Issues – Hell Strip Identifier

These issues map to the architecture layers and early phases.  
They are written so they can be copied into GitHub Issues (or created via `gh issue create`).  
Suggested labels: `agent-ready`, `imagery`, `plants`, `backend`, `frontend`, `docs`, `phase-0`, `phase-1`.

---

## Issue 1: Project scaffolding and monorepo structure

**Title:** Scaffold monorepo with frontend, backend, and ml directories

**Labels:** `agent-ready`, `phase-0`, `docs`

**Body:**
Set up the initial repository structure matching the agreed architecture:

```
hell-strip-identifier/
├── frontend/
├── backend/
├── ml/
├── data/
├── infra/
└── .github/workflows/
```

- Add root `README.md` with project overview, goals (US NAIP start, global later), and high-level architecture diagram reference.
- Add `backend/requirements.txt` with core dependencies: fastapi, uvicorn, pystac-client, planetary-computer, rasterio, geopandas, shapely, httpx.
- Add `frontend/package.json` skeleton (Next.js or Vite + React + MapLibre).
- Add a basic `docker-compose.yml` that can start the backend.
- Include a short `CONTRIBUTING.md` noting how agentic workflows will be used.

Acceptance criteria:
- Repo structure exists and is documented.
- `docker-compose up` can at least start a FastAPI health-check endpoint.
- README explains the NAIP → detection → plant recommendation flow.

---

## Issue 2: NAIP STAC client and tile fetch service

**Title:** Implement Planetary Computer NAIP STAC search and signed tile fetch

**Labels:** `agent-ready`, `imagery`, `backend`, `phase-1`

**Body:**
Create the imagery ingestion service that talks to Microsoft Planetary Computer.

Tasks:
- Implement a service class (e.g. `backend/app/services/imagery.py`) that:
  - Opens the Planetary Computer STAC catalog with signing.
  - Searches the `naip` collection by bounding box and optional year.
  - Returns the most recent suitable item(s).
  - Signs asset URLs.
  - Downloads or streams a clipped window of the Cloud-Optimized GeoTIFF for a given AOI.
- Add a simple FastAPI endpoint: `POST /api/imagery/search` that accepts a bbox and returns item metadata + signed URLs.
- Include a small test or notebook example for a known location (e.g. a few blocks in Austin or Houston).

Acceptance criteria:
- Can retrieve and clip a NAIP tile for a user-supplied bounding box.
- Code handles signing and basic error cases (no coverage, network issues).
- Documented with a short usage example.

---

## Issue 3: Baseline hell-strip detection pipeline (rule-based or simple CV)

**Title:** Create baseline hell-strip detector from NAIP imagery

**Labels:** `agent-ready`, `imagery`, `ml`, `phase-1`

**Body:**
Build the first version of the detection pipeline that turns a NAIP tile into candidate hell-strip polygons.

Approach (start simple, iterate later):
- Load clipped NAIP image.
- Compute a vegetation index (NDVI) if NIR band is available.
- Apply basic edge or color-based heuristics, or a lightweight pre-trained segmentation model, to identify sidewalks/roads and intervening grass.
- Polygonize the result.
- Filter polygons by typical hell-strip geometry (narrow width ~2–10 ft, elongated, adjacent to road/sidewalk).
- Return GeoJSON.

Deliverables:
- `backend/app/services/detection.py` (or `ml/inference.py`) with a clear function: `detect_hell_strips(image, transform) -> GeoDataFrame`.
- Endpoint: `POST /api/detect` that accepts a bbox, runs imagery + detection, and returns GeoJSON.
- Example output for one pilot block saved in `data/`.

Acceptance criteria:
- Produces reasonable candidate polygons on at least one real NAIP tile.
- Geometry filters are configurable.
- Code is modular so a better ML model can replace the baseline later.

---

## Issue 4: Plant recommendation service using rootfast

**Title:** Implement plant recommendation engine with rootfast API

**Labels:** `agent-ready`, `plants`, `backend`, `phase-2`

**Body:**
Create the plant selection component.

Tasks:
- Implement a client for https://api.rootfast.org (or equivalent USDA-based source).
- Given a lat/lon or county:
  - Resolve hardiness zone / county.
  - Query native plants.
  - Filter and rank for hell-strip suitability (height ≤ ~3 ft, full sun, drought-tolerant, compact form, pollinator value).
- Expose `GET /api/plants?lat=&lon=` or `POST /api/plants/recommend` that returns a ranked list with common name, scientific name, height, bloom notes, and photo URL when available.
- Add simple caching (in-memory or Redis) for repeated locations.

Acceptance criteria:
- Returns sensible native plant lists for a few test locations.
- Ranking logic is documented and easy to adjust.
- Handles missing data gracefully.

---

## Issue 5: Core API surface and schemas

**Title:** Define core FastAPI endpoints and Pydantic/GeoJSON schemas

**Labels:** `agent-ready`, `backend`, `phase-1`

**Body:**
Establish the main API contract that the frontend will use.

Endpoints to implement (or stub cleanly):
- `POST /api/areas/search` – accept bbox or address, trigger detection, return hell-strip GeoJSON FeatureCollection.
- `GET /api/strips/{id}/plants` – plant recommendations for a specific strip.
- `GET /health`

Define Pydantic models / GeoJSON schemas for:
- HellStrip (id, geometry, properties: area, estimated_width, confidence)
- PlantRecommendation
- AreaSearchRequest / Response

Acceptance criteria:
- OpenAPI docs are clear.
- Endpoints return consistent GeoJSON and JSON.
- Error responses are standardized.

---

## Issue 6: Frontend map skeleton with overlay support

**Title:** Create map UI skeleton that can display hell-strip GeoJSON

**Labels:** `agent-ready`, `frontend`, `phase-3`

**Body:**
Build the initial interactive map.

Tasks:
- Set up Next.js or Vite + React project.
- Integrate MapLibre GL JS (or Leaflet).
- Add a basemap (MapLibre streets or a simple NAIP tile layer if easy).
- Allow the user to draw or select a bounding box / click an area.
- Fetch results from the backend ` /api/areas/search` endpoint.
- Render returned hell-strip polygons as a vector overlay.
- Basic styling for selected vs unselected strips.
- Placeholder side panel for plant recommendations.

Acceptance criteria:
- Map loads and can display sample GeoJSON hell strips.
- User can trigger a search for a small area.
- Clean, minimal UI that can be extended.

---

## Issue 7: Pilot ground-truth samples and evaluation notes

**Title:** Collect small ground-truth set and document evaluation approach

**Labels:** `docs`, `imagery`, `phase-0`, `phase-1`

**Body:**
Create a small labeled dataset for the pilot city so detection quality can be measured.

Tasks:
- Choose 5–10 representative blocks (mix of residential streets).
- Manually outline a few hell strips (or mark clear examples) using the NAIP imagery.
- Save as GeoJSON in `data/ground_truth/`.
- Write a short note in `docs/evaluation.md` describing:
  - How to compute simple precision/recall or visual checks.
  - Known failure modes to watch for (trees, driveways, wide medians, etc.).

Acceptance criteria:
- At least one small ground-truth file exists.
- Evaluation notes are written so later issues can reference them.

---

## Suggested order to create / assign

1. Issue 1 (scaffolding) – unblocks everything  
2. Issue 2 (NAIP client)  
3. Issue 5 (API schemas)  
4. Issue 3 (baseline detector)  
5. Issue 4 (plants)  
6. Issue 6 (frontend)  
7. Issue 7 (ground truth) – can run in parallel

These issues are sized for agentic workflows: label any of them `agent-ready` and the Issue Implementer workflow can pick them up.
