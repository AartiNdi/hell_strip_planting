---
on:
  issues:
    types: [opened, labeled]
permissions: read-all
safe-outputs:
  add-comment:
  add-labels:
  create-pull-request:
engine: copilot
---

# Issue Implementer

When an issue is labeled `agent-ready` (or created with that label), implement the requested work and open a pull request.

## Instructions

1. Read the issue title, body, and any linked discussion. Prefer implementing against the acceptance criteria stated in the issue.
2. Determine the correct component and place code in the monorepo layout:
   - Imagery / detection pipeline → `backend/app/services/` (imagery.py, detection.py) or `ml/`
   - Plant recommendation engine → `backend/app/services/plants.py`
   - Frontend / map UI → `frontend/`
   - Docs / tests → appropriate location
3. Implement a focused, well-scoped solution. Prefer small, reviewable changes that match one issue.
4. Include or update tests where practical (especially for geometry filters and plant ranking logic).
5. Follow existing code style and add clear comments for geospatial or botanical logic.
6. Open a pull request that references the issue and summarizes what was done and how to test it.
7. If the task is ambiguous or requires human decisions (e.g., model architecture choice, plant ranking weights), comment on the issue asking for clarification instead of guessing.

## Constraints

- Do not modify production credentials or secrets.
- Keep changes limited to the scope of the issue.
- Prefer using public data sources (Planetary Computer NAIP, rootfast API).
- Keep imagery access behind a thin interface so the NAIP STAC client can later be swapped for other sources (global coverage goal).
- Keep the baseline detector simple and replaceable.
