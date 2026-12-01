---
on:
  schedule:
    - cron: "weekly on monday"  # Fuzzy schedule to distribute load
  workflow_dispatch:
permissions: read-all
safe-outputs:
  create-issue:
engine: copilot
---

# Weekly Data Health Check

Check the health of key external data sources used by the project and open an issue if problems are found.  
This workflow is US-specific for now (NAIP + rootfast). A future global health check can be a separate workflow.

## Instructions

1. Verify the Microsoft Planetary Computer NAIP STAC API is reachable and returns results for a known test bounding box.  
   Use a small area in the Houston, TX metro (e.g., around Woodloch or a nearby residential block) or Austin as the reproducible test location.  
   **Search only — do not download full tiles.**
2. Verify the rootfast plant API (https://api.rootfast.org) responds correctly to a sample query (e.g., plants native to Harris County, TX or a nearby county).
3. If either source is unreachable, returns errors, or has changed in a breaking way, create a new issue titled "Data source health alert" with details and a suggested next step.
4. If both are healthy, do nothing (or leave a brief comment in an existing tracking issue if one exists).
5. Keep the check lightweight — no large downloads.

## Test Queries (examples)

- NAIP: search for recent imagery covering a small Houston-area bbox.
- rootfast: GET plants for a Texas county endpoint.
