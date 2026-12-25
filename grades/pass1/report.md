# Grade pass 1: D

Four contradicted statements in generated documentation (honesty cap D), with near-copy collection docs.
Graded the local tree at 8593d35 with the published data in place; rashid 0 errors, 0 warnings.

| Area | Grade | Main reason |
|---|---|---|
| Machine contract | A | rashid clean; every column described |
| Honesty | D | F1 to F4: assets keys, column types, regional recipe, file:size promise |
| Documentation | A | every level documented with sources |
| Access | A | 62/62 queries ran against published URLs |
| Visuals | B | identical sibling thumbnails; a tile seam |
| Organization | A | project, then one collection per PGC product |
| Maintenance | A | updated, via/canonical, contact, generated docs |
| Concision | C | 40 doc pairs at 0.9 similarity or more |

A requirements: all met (registry waived). A+: not met (candid, experience).

Findings and fixes: see [report.json](report.json) F1 to F7. Fixed in the next commits:
per-collection asset descriptions, description-only shared column reference, ST_Intersects in the
regional recipe, a qualified file:size promise, collection-specific recipes, focused thumbnails
drawn as one image source.

Not checked: PGC's accuracy statement was not re-fetched.
