# Hell Strip Identifier

Hell Strip Identifier is a local application designed to find likely narrow
planting strips from aerial imagery and recommend suitable native plants.

The current application can search Microsoft Planetary Computer for recent US
NAIP imagery covering a small bounding box and return metadata about the clipped
raster. Candidate-strip detection, plant recommendations, and the interactive map
are not available yet.

## Requirements

- [uv](https://docs.astral.sh/uv/)
- An internet connection when searching for NAIP imagery

## Install and run

From the repository root, install the locked dependencies:

```bash
uv sync --locked
```

Start the local API:

```bash
uv run hell-strip-planting
```

The API is available at `http://127.0.0.1:8000`. Interactive documentation is
available at `http://127.0.0.1:8000/docs`.

## Check that the application is running

```bash
curl http://127.0.0.1:8000/health
```

Expected response:

```json
{"status":"ok"}
```

## Search for imagery

Send an EPSG:4326 bounding box in `[west, south, east, north]` order. The optional
`year` field restricts results to imagery acquired during that year.

```bash
curl -X POST http://127.0.0.1:8000/api/imagery/search \
  -H 'Content-Type: application/json' \
  -d '{
    "bbox": [-95.4115, 30.2165, -95.4105, 30.2175],
    "year": 2024
  }'
```

When matching imagery exists, the response includes:

- the selected NAIP item identifier and acquisition time;
- the requested footprint as an EPSG:4326 polygon;
- the clipped raster's native coordinate reference system;
- pixel dimensions and band order.

The API does not return the raster asset URL or its temporary signing credentials.
It reads only the raster window needed for the requested area.

Search boxes are limited to a 500-metre longest side and an area of 0.25 square
kilometres. Invalid or oversized boxes, missing coverage, and upstream service
failures return a structured error response.

## Project structure

- `src/hell_strip_planting/`: application code, API contracts, and imagery access.
- `tests/`: automated tests and deterministic fixtures.
- `frontend/`: interactive map application when it becomes available.
- `data/ground_truth/`: reviewed evaluation data when it becomes available.
- `Prompt.md`: product goals, requirements, and constraints.
- `Plan.md`: implementation phases and acceptance criteria.
- `Implement.md`: repository development runbook.
- `Documentation.md`: current status, decisions, and validation evidence.
