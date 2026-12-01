---
on:
  pull_request:
    types: [opened, synchronize, reopened]
permissions: read-all
safe-outputs:
  add-comment:
  submit-pull-request-review:
engine: copilot
---

# Pull Request Reviewer

Review the pull request for correctness, especially around geospatial logic and plant data.

## Instructions

1. Examine the changed files and the PR description.
2. Check for:
   - Correct handling of NAIP / STAC imagery (projections, clipping, band order). NAIP is typically in UTM; output GeoJSON should be EPSG:4326.
   - Reasonable geometry filters for hell strips (width, area, adjacency to sidewalk/road).
   - Accurate use of plant nativity and hardiness data. Plant ranking logic should be configurable and documented.
   - Presence of tests or clear manual verification steps (prefer a known Houston or Austin block as a test bbox).
   - No introduction of invasive species recommendations.
   - Change stays within one issue’s scope.
   - Nothing that hard-codes NAIP in a way that would block future global imagery sources.
3. Leave a review comment summarizing findings.
4. If the changes look solid and well-tested, approve the review. Otherwise request changes with specific suggestions.
5. Be constructive and specific. Prefer actionable feedback over generic comments.

## Focus Areas

- Imagery pipeline accuracy, CRS handling, and efficiency
- Plant recommendation relevance for hell-strip conditions and configurability
- Code clarity, maintainability, and modularity
