# Montgomery County pilot ground truth

**Version:** 1.0, human accepted on December 27, 2026. All 18 decisions are recorded in `review.json`.

This is imagery-interpreted ground truth for the traditional sidewalk-to-curb
planting-strip detector. All polygons were reviewed and accepted before accuracy metrics were calculated.

## Pilot blocks

The approved bounds are in west, south, east, north order (EPSG:4326). All three
are inside the D-008 search-area cap.

| Block | Bounds | Draft strip polygons | Review areas | Uncertain areas | Approx. scored coverage |
| --- | --- | ---: | ---: | ---: | ---: |
| Lake Day Drive, Grand Central Park (77304) | `[-95.4738,30.2707,-95.4716,30.2727]` | 1 | 6 | 3 | 27.0% |
| Graystone Hills Drive (77304) | `[-95.4975,30.3399,-95.4953,30.3419]` | 0 | 4 | 3 | 12.1% |
| Woodloch (D-009) | `[-95.4115,30.2165,-95.4105,30.2175]` | 0 | 1 | 0 | 100% |

Coverage is the area of the union of review windows minus uncertain masks as a
fraction of the corresponding block. The displayed estimates use the recorded
source-view extent oversampled 4× in each dimension. They measure annotation
coverage, not detector accuracy.

## Source and provenance

The labels were drawn independently of detector predictions using public-domain
USDA NAIP RGB imagery. All three original acquisitions have 0.6 m ground sample
distance and a common date, October 13, 2024. USDA's Texas flight-date index
independently confirmed that date and four-band acquisition at each block.

| Block | USDA mosaic object ID | USDA tile name | Planetary Computer item ID |
| --- | ---: | --- | --- |
| Lake Day Drive | 174847 | `m_3009545_sw_15_060_20241013` | `tx_m_3009545_sw_15_060_20241013` |
| Graystone Hills Drive | 174845 | `m_3009545_nw_15_060_20241013` | `tx_m_3009545_nw_15_060_20241013` |
| Woodloch | 174812 | `m_3009553_ne_15_060_20241013` | `tx_m_3009553_ne_15_060_20241013` |

Imagery credit: U.S. Department of Agriculture, Farm Production and Conservation
Business Center, Geospatial Enterprise Operations (USDA FPAC-BC-GEO).

- [USDA NAIP metadata and public-domain declaration](https://catalog.data.gov/dataset/national-agriculture-imagery-program-naip-imagery)
- [USDA attribution policy](https://www.fsa.usda.gov/help/policies-and-links)
- [USDA Texas 2024 flight-date index](https://www.arcgis.com/home/item.html?id=671940eea1fd4971811428f3a1a98471)
- [USDA authoritative NAIP imagery service](https://apps.geo.fpac.usda.gov/geo-imagery/rest/services/naip/conus_naip/ImageServer)
- [USGS corroborating public-domain NAIP description](https://imagery.nationalmap.gov/arcgis/rest/services/USGSNAIPImagery/ImageServer/)

Planetary Computer's NAIP collection continues to declare `proprietary` despite
the USDA and USGS public-domain descriptions. The underlying acquisition was
matched independently by USDA tile name and visually compared. No Planetary
Computer imagery is distributed with the dataset. USDA imagery is the approved
annotation reference, while the existing Planetary Computer detector pipeline
remains the intended source of predictions.

`manifest.json` records the exact bounding box, matching tile names, USDA mosaic
object IDs, source image extent, pixel dimensions and SHA-256 digest of each
temporary USDA-rendered reference PNG. The PNG digest is an audit of the preview
received at annotation time. A future provider rendering change may produce a
different digest even when the tile is unchanged.

### Reopen the annotation reference

Use the USDA imagery service's `exportImage` operation with these parameters
from the block in `manifest.json`. This reconstructs the reference view without
downloading a full NAIP tile.

| Parameter | Value |
| --- | --- |
| `bbox` | Comma-separated `source_view_extent_epsg3857` |
| `bboxSR`, `imageSR` | `3857` |
| `size` | Comma-separated `source_view_pixels` (width, height) |
| `adjustAspectRatio` | `false` |
| `format` | `png32` |
| `bandIds` | `0,1,2` |
| `mosaicRule` | JSON `{"mosaicMethod":"esriMosaicLockRaster","lockRasterIds":[OBJECT_ID]}` (substitute the block's `usda_object_id`) |
| `f` | `json` to verify returned extent, then `image` to view RGB |

The GeoJSON is independent of any local preview file. No imagery files are
stored in the repository.

## Annotation protocol and interpretation

The agent visually inspected the USDA RGB images without opening detector
predictions, zoomed into the original pixels, and manually traced vertices on
the displayed pixel grid. Each pixel-edge location was converted using the
server-reported north-up EPSG:3857 extent and image dimensions, then transformed
to EPSG:4326 with Rasterio. Exterior rings are closed and counterclockwise
according to RFC 7946. The extra decimal places preserve coordinate alignment;
they do not imply sub-pixel or survey accuracy.

Each block is a GeoJSON FeatureCollection. Every feature has a stable ID,
human-review status, note and one of the following roles.

| Role | Meaning |
| --- | --- |
| `strip` | Positive planting area identified for evaluation. The human's specific classification of LD-R03 supersedes its original exclusion as a landscaped island. |
| `review_area` | The explicit window where the annotation has enough visual context to assess detections. Portions without a target inside this window are reviewed negatives. |
| `uncertain_area` | A shadow, canopy, crossing or indistinct frontage for which the relationship cannot be established. Excluded from scoring even if it overlaps a review window. |

Everything outside review areas remains unscored. The uncertain masks highlight
specific ambiguity observed in the aerial images; they are not an exhaustive
map of all unreviewed terrain.

- Lake Day Drive: the human identified LD-R03, the landscaped island, as the
  sole planting strip. The three earlier proposed strips were removed. The
  LD-R03 is now a MultiPolygon with two vegetated components excluding its
  internal paved path, as requested. LD-R07 preserves its scoring window, so
  the path is a negative surface. The other review
  windows and uncertain masks remain.
- Graystone Hills: the human observed that the area appears to lack sidewalks.
  GH-S01 was removed; the visible review windows are negative examples.
  Shaded corridors remain unscored pending confirmation of their visibility.
- Woodloch: the human identified the entire site as vegetated area. The prior
  small review windows and uncertainty polygon were replaced with one full-box
  proposed negative review window (WL-R04).

Ground type, legal sidewalk status, property boundaries and planting
permission cannot be established from this imagery. The narrowest verge edges
span only a few source pixels. Field checks or human corrections may be needed.

## Human review

Review the green LD-R03 boundary and its excluded internal paved path.
Check that the cyan review windows
contain only confidently interpretable context, and that orange uncertain
areas are excluded. If a visible strip was missed, identify it by block and
location. If a feature is ambiguous, identify its ID so its geometry or role can
be corrected before evaluation. Enlarging or refining the reviewed areas is
also possible in a future dataset revision. Every feature in version 1.0 was accepted.

The local interactive review page provides Accept, Reject and Pending options
and an optional comment for each annotation ID. Select **Download review JSON**
and return the exported file when finished. This records decisions for the
current dataset version without directly modifying the GeoJSON.

Run the offline structural checks from the repository root:

```bash
uv run pytest tests/test_ground_truth.py
```

The checks enforce coordinate order and bounds, closed counterclockwise simple
rings, unique IDs, and strip containment in eligible review windows. They do
not establish accuracy of visual interpretation.

## Evaluation protocol and reproduction

Use the same approved 2024 bounds and unchanged baseline detector. The procedure
below was implemented after the annotation gate. Reproduce the saved evaluation offline:

```bash
uv run python -m hell_strip_planting.evaluation data/ground_truth data/ground_truth/predictions
```

The prediction captures use the same service and detector called by the API, with the default detector configuration and matching 2024 source item. The safe GeoJSON captures and evaluation JSON are stored separately from annotations.

1. Obtain candidate GeoJSON for each block using
   `POST /api/areas/search` with its manifest bounds and `year: 2024`.
   Verify the NAIP item ID and date, using `include_preview=true` if needed.
   Record the detector version and its default configuration. Keep predictions
   separate from annotations and preserve the exact input response as safe
   GeoJSON, without embedded preview imagery.
2. Reproject candidate and annotation geometry to EPSG:26915 (NAD83 / UTM
   zone 15N, in metres), which covers all three sites. Construct a 0.6 m square
   grid whose projected edges are snapped outward to integer multiples of 0.6
   m from the projected bounding-box extent. Rasterize the geographic box,
   review areas, uncertain areas, targets and candidate polygons onto that
   identical grid using centre-of-cell membership (`all_touched=False`).
3. Define the valid evaluation mask `E` as the bounding-box mask intersected
   with unioned review areas, minus unioned uncertain areas. Union positive
   strip masks and prediction masks separately, intersect both with `E`, then
   count the following in evaluated pixels: true positive (TP) belongs to both
   masks, false positive (FP) to prediction only, false negative (FN) to target
   only. Report evaluated coverage, TP/FP/FN, and their area in m²
   (each cell represents 0.36 m²).
4. Calculate these area-based metrics per block and across all blocks using
   summed TP/FP/FN (micro average):

   - Precision = TP / (TP + FP)
   - Recall = TP / (TP + FN)
   - F1 = 2 × TP / (2 × TP + FP + FN)
   - Intersection over Union = TP / (TP + FP + FN)

   Record undefined metrics as unavailable whenever the denominator is zero.
   Graystone and Woodloch contain no positive labels in the revised draft
   review windows, so site-level recall has no denominator. Also record the
   number of predictions wholly outside the evaluation mask.
5. Review candidate-level failure cases such as misses, fragmented polygons,
   merged polygons, driveway interruptions, island detections, canopy and
   shadow. A possible supplementary object-based evaluation matches individual
   targets and clipped candidates one-to-one at IoU ≥ 0.5, processing pairs
   from highest to lowest IoU with stable ID tie-breaking. It can distinguish
   over-segmentation that area scores alone may hide; the proposed cutoff is
   open to review before reporting that supplementary metric.

This is a small, deliberately selected and partially annotated evaluation
sample. Its accuracy estimates will apply to reviewed visible windows and
will not generalize to an entire neighbourhood, county or national dataset.
The imagery and annotations are not survey-grade. No ranking or detector
threshold tuning is part of this annotation stage.

## Baseline results (December 27, 2026)

| Block | Evaluated cells | TP | FP | FN | Precision | Recall | F1 | IoU |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Lake Day | 35,239 | 0 | 965 | 3,727 | 0 | 0 | 0 | 0 |
| Graystone | 15,765 | 0 | 308 | 0 | 0 | unavailable | 0 | 0 |
| Woodloch | 29,665 | 0 | 323 | 0 | 0 | unavailable | 0 | 0 |
| Micro aggregate | 80,669 | 0 | 1,596 | 3,727 | 0 | 0 | 0 | 0 |

The aggregate false-positive area is 574.56 m² and the missed target area is
1,341.72 m². The detector returned 97, 68 and 5 candidates respectively; 69,
60 and 0 were entirely outside the evaluation mask. Visual comparison showed
false positives along residential lawns/fence or roof edges at Lake Day,
near homes and playground vegetation at Graystone, and canopy at Woodloch.
No detection overlapped the accepted Lake Day planting island at the scored
pixel resolution. Its largely tan appearance may contribute to poor NDVI
response, but individual threshold contributions were not diagnosed. These
results establish a limited baseline and do not imply county-wide performance.
No supplementary object-score threshold or detector tuning was applied.
