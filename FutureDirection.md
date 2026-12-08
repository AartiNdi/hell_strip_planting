# Future Direction

This file records possible product directions beyond the currently authorized
milestones. It is not an implementation plan and does not authorize additional
scope, dependencies, data sources, or external services.

## Broader urban planting-site discovery

The product may eventually expand beyond traditional sidewalk-to-curb hell strips
to identify a broader set of candidate urban planting strips. Potential site types
include:

- sidewalk-to-curb strips;
- road medians;
- parking-lot edges;
- roadside or driveway-adjacent strips; and
- suitable margins near drainage areas.

The detector should first identify narrow vegetated candidates near impervious
surfaces without claiming that every candidate is a traditional hell strip. Until
the product has enough evidence to classify a site, its type should remain
`unknown` or `unclassified`.

Detection and planting suitability are separate questions. A visually plausible
candidate must not be presented as automatically plantable. Later evaluation may
need to consider:

- land ownership and permission;
- underground and overhead utilities;
- traffic visibility and road safety;
- pedestrian access and accessibility;
- drainage and stormwater function;
- maintenance access and responsibilities; and
- local rules or planting restrictions.

Shadows, pavement, buildings, and tree canopy are detection errors rather than
candidate planting sites. Human inspection should remain part of evaluation until
the relevant site type and suitability checks are implemented and validated.