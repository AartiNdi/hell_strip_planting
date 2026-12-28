# Hell Strip Identifier

Hell Strip Identifier is an exploratory local application designed to find likely narrow
planting strips from aerial imagery and help users explore locally native plants.

Enter a small US bounding box in the local web interface to find candidate
planting strips or inspect the available NAIP imagery from Microsoft Planetary
Computer.

## Requirements

- [uv](https://docs.astral.sh/uv/)
- [Node.js](https://nodejs.org/) 22 or newer, including npm
- An internet connection when searching for NAIP imagery or plant recommendations

## Install and run

From the repository root, install the locked backend and frontend dependencies:

```bash
uv sync --locked
cd frontend
npm ci
```

Start the local API from the repository root:

```bash
uv run hell-strip-planting
```

The API is available at `http://127.0.0.1:8000`. Interactive documentation is
available at `http://127.0.0.1:8000/docs`.

In a second terminal, start the web interface:

```bash
cd frontend
npm run dev
```

Open `http://127.0.0.1:5173` and enter the bounding-box coordinates and an optional
acquisition year. The local development server forwards API requests to port 8000.

- Choose **Find candidate strips** to view the clipped NAIP aerial image with
  candidate polygons overlaid. Use the map layer controls to show or hide imagery
  and polygons independently. Use **Zoom in**, **Zoom out**, and **Fit area** to
  navigate the map. Select a polygon on the map or choose its ID from the
  keyboard-accessible list to inspect its area, estimated width, and heuristic
  confidence on a 0–1 scale. The native plants for the selected candidate appear
  beside the map on larger screens and below it on smaller screens. Use
  **View native plants** to jump to the recommendations, **Plant sources** to see
  provenance, **Load more plants** for further results, and **Clear selection**
  to return to the list.
- Choose **Search NAIP imagery** to inspect the footprint and clipped-raster
  metadata on a plain map background. Then choose **Find strips in this area**
  to search the same submitted bounds and year.

Results show the submitted bounds and year so you can identify which request
they belong to when editing the search inputs. You can cancel a pending search,
retry a failed request, or reset the form to the saved pilot bounds.

The detector estimates candidates from vegetation and shape in the raster.
In the small [reviewed Montgomery County evaluation](data/ground_truth/README.md),
it missed the only human-identified planting strip and reported false positives.
Verify sidewalks, curbs, and planting suitability on site. Plant recommendations
currently cover Texas counties. They describe locally native plants screened
against both accepted invasive lists and include available attributes for
assessing suitability at the selected site.

## Privacy and data sources

Run the application on your own computer. The API accepts local hostnames and
the documented server binds to the loopback interface. Imagery searches send
bounding-box coordinates to Microsoft Planetary Computer. Plant searches send
the selected location to the US Census Geocoder; Rootfast receives county and
plant identifiers. The Texas invasive-list services receive requests for their
public lists. API responses are marked to prevent HTTP caching, the provider
cache is in memory, and the project server disables access logging because
plant requests contain coordinates. External providers may retain request data
under their own policies.

Imagery is used for local inspection. USDA describes NAIP as public-domain data,
but Planetary Computer's current collection metadata differs. The ground-truth
annotations use USDA-authoritative imagery. See the
[evaluation dataset provenance](data/ground_truth/README.md) for sources and
attribution.

Imagery credit: U.S. Department of Agriculture, Farm Production and
Conservation Business Center, Geospatial Enterprise Operations.

## Check that the application is running

```bash
curl http://127.0.0.1:8000/health
```

Expected response:

```json
{"status":"ok"}
```

## Search through the API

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

To run the raster-only baseline detector for the same bounded area:

```bash
curl -X POST http://127.0.0.1:8000/api/areas/search \
  -H 'Content-Type: application/json' \
  -d '{
    "bbox": [-95.4115, 30.2165, -95.4105, 30.2175],
    "year": 2024
  }'
```

This response is an EPSG:4326 GeoJSON FeatureCollection. Each candidate includes
projected area, estimated width, and a heuristic confidence score. The detector
uses only raster vegetation and geometry signals; it does not confirm site type,
property boundaries, right-of-way, or planting permission.

For a georeferenced aerial preview, append `?include_preview=true` to the
area-search URL. The GeoJSON response then includes a `preview` member containing
a base64 PNG, its four EPSG:4326 image corners (top-left clockwise), pixel
dimensions, NAIP item ID, and acquisition timestamp. The preview and candidate
geometry come from the same clipped image.

Search boxes are limited to a 500-metre longest side and an area of 0.25 square
kilometres. Invalid or oversized boxes, missing coverage, and upstream service
failures return a structured error response.

## Explore native plants through the API

Use the selected strip's longitude and latitude in EPSG:4326. For example, to
explore the plants native to Montgomery County, Texas:

```bash
curl 'http://127.0.0.1:8000/api/strips/strip-001/plants?longitude=-95.411&latitude=30.217&limit=10'
```

The response includes the county, approximate county-level hardiness zone when
available, and plants checked against the Texas Department of Agriculture and
Texas Invasive Species Institute lists. Plants are ordered alphabetically by
scientific name. Available characteristics, missing attributes and source
references accompany each result.

The page size (`limit`) is 1–20 native taxa examined, with a default of 10.
Screening may return fewer plants or an empty page. Use the returned `next_offset`
as the `offset` query parameter to continue until `next_offset` is `null`.
`source_total` is the county catalogue count before screening.

Plant recommendations currently cover Texas only. The lists provide evidence
that plants are locally native and absent from the checked invasive lists. Review
the available attributes and actual site conditions before choosing plants.

## Project structure

- `src/hell_strip_planting/`: application code, API contracts, imagery access,
  raster-only detection, and native-plant recommendations.
- `tests/`: automated tests and deterministic fixtures.
- `frontend/`: Vite, React, TypeScript, and MapLibre web interface.
- `data/ground_truth/`: reviewed pilot data, provenance, and baseline evaluation.
- `Prompt.md`: product goals, requirements, and constraints.
- `Plan.md`: implementation phases and acceptance criteria.
- `Implement.md`: repository development runbook.
- `Documentation.md`: current status, decisions, and validation evidence.
