# ArcticDEM

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/pgc-dems/arcticdem/catalog.json) · [Source repository](https://github.com/portolan-mirrors/pgc-dems) · [Report a problem](https://github.com/portolan-mirrors/pgc-dems/issues) · [Hosting repository](https://source.coop/portolan-mirrors/pgc-dems)

> Agents and scripts: read [AGENTS.md](AGENTS.md) first.

ArcticDEM: 2 m digital surface models of all land north of 60 degrees north, including Greenland, Alaska (2007 to May 2022) and Kamchatka, from the Polar Geospatial Center. Time-stamped strips, and mosaics at 2, 10 and 32 m.

| Collection | Holds | Period | Linked data |
|---|---|---|---|
| [ArcticDEM DEM strips, version s2s042, 2m](arcticdem-strips-s2s042-2m/README.md) | 26,350 strips | 2008-07-19 to 2025-11-24 | 14.2 TB |
| [ArcticDEM DEM strips, version s2s041, 2m](arcticdem-strips-s2s041-2m/README.md) | 606,436 strips | 2007-11-25 to 2024-12-31 | 276.5 TB |
| [ArcticDEM DEM mosaic v4.1, 2m](arcticdem-mosaics-v4-1-2m/README.md) | 9,126 tiles | 2007-11-05 to 2021-11-09 | 17.7 TB |
| [ArcticDEM DEM mosaic v4.1, 10m](arcticdem-mosaics-v4-1-10m/README.md) | 2,485 tiles | 2007-11-05 to 2021-11-09 | 1.1 TB |
| [ArcticDEM DEM mosaic v4.1, 32m](arcticdem-mosaics-v4-1-32m/README.md) | 2,485 tiles | 2007-11-05 to 2021-11-09 | 128 GB |
| [ArcticDEM DEM mosaic v3.0, 2m](arcticdem-mosaics-v3-0-2m/README.md) | 9,228 tiles | 2008-02-15 to 2017-09-10 | 17.0 TB |
| [ArcticDEM DEM mosaic v3.0, 10m](arcticdem-mosaics-v3-0-10m/README.md) | 2,488 tiles | 2008-02-15 to 2017-09-10 | 807 GB |
| [ArcticDEM DEM mosaic v3.0, 32m](arcticdem-mosaics-v3-0-32m/README.md) | 2,488 tiles | 2008-02-15 to 2017-09-10 | 83 GB |

## Strips and mosaics

PGC publishes two kinds of DEM. Its [products guide](https://www.pgc.umn.edu/guides/stereo-derived-elevation-models/pgc-dem-products-arcticdem-rema-and-earthdem/) explains the difference:
"The DEM strips are extracted from Vantor WorldView-1, WorldView-2 and WorldView-3 imagery and correspond to specific times and dates, being especially valuable for time-sensitive analyses. The mosaic tiles are most currently compiled using a median-style mosaicking method, which provides the median value of elevations from repeat strip DEMs at each pixel, with filtering applied to remove outliers." It adds: "Mosaics are not intended for temporal research and are most valuable for visualizations and comprehensive coverage."

- **Strips** are 2 m only. Each strip DEM segment comes from one stereo pair and has its
  acquisition time, a match-point raster (`matchtag`), a quality bitmask (`mask`), a 10 m
  hillshade and metadata text files. Use them to measure change between dates. The guide says
  strips are not registered to altimetry (no ground control).
- **Mosaics** are tiles built from the whole stack of strips. They come at 2 m (50 by 50 km
  subtiles) and at 10 m and 32 m (100 by 100 km tiles), with rasters of the median absolute
  deviation, the count of contributing DEMs and the date range of each pixel (from v4.1 and
  REMA v2.0). Mosaics are registered and edited (water flattening, blunder filtering); see the
  guide's methodology section.

### Versions

| Product | Version | PGC's release | Method | In this catalog |
|---|---|---|---|---|
| Strips, all projects | s2s042 | Not in the products guide yet; every item's `published` date is 2026-12-24 | Not described yet | ArcticDEM, REMA |
| Strips, all projects | s2s041 | October 2022 | Data mask included, not applied; improved scene merging | ArcticDEM, REMA, EarthDEM |
| ArcticDEM mosaic | v4.1 | July 2023 | Median-style | 2, 10, 32 m |
| ArcticDEM mosaic | v3.0 | September 2018 | Manual selection | 2, 10, 32 m |
| REMA mosaic | v2.0 | October 2022 | Median-style | 2, 10, 32 m |

The guide says: "Current DEM strips supercede all previous versions." It was written before
s2s042, a new release in PGC's bucket and STAC that the guide does not yet describe. Most of its
strips were acquired in 2024 and 2025 (see each strip collection's partitions), so it adds recent
strips rather than reprocessing s2s041, and both are mirrored. PGC still serves ArcticDEM mosaic
v3.0 beside v4.1, so both are mirrored too.
<!-- Most arcticdem-strips-s2s042-2m strips were acquired in 2024 or 2025:
SELECT count(*) FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s042-2m/index/year=*/items.parquet', hive_partitioning = false)
HAVING count(*) FILTER (WHERE year(datetime) IN (2024, 2025)) * 2 <= count(*)
-->
<!-- Most rema-strips-s2s042-2m strips were acquired in 2024 or 2025:
SELECT count(*) FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s042-2m/index/year=*/items.parquet', hive_partitioning = false)
HAVING count(*) FILTER (WHERE year(datetime) IN (2024, 2025)) * 2 <= count(*)
-->

See the [catalog README](../README.md) for versions, licence, acknowledgement and how the catalog
stays current.
