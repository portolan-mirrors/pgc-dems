# PGC open DEMs: ArcticDEM, REMA and EarthDEM

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/pgc-dems/catalog.json) · [Source repository](https://github.com/portolan-mirrors/pgc-dems) · [Report a problem](https://github.com/portolan-mirrors/pgc-dems/issues) · [Hosting repository](https://source.coop/portolan-mirrors/pgc-dems)

> Agents and scripts: read [AGENTS.md](AGENTS.md) first.

A Portolan catalog of the Polar Geospatial Center's open digital elevation models: ArcticDEM, REMA (Antarctica) and the public part of EarthDEM. It covers 14 collections, every one in PGC's STAC: 2 m time-stamped strip DEMs and seamless mosaics at 2, 10 and 32 m. The 7,946,051 files (555.6 TB) stay in PGC's AWS bucket. This catalog adds STAC-GeoParquet indexes of PGC's own STAC items, overviews, strip footprints and documentation.

| Project | Collection | Rows | Period |
|---|---|---:|---|
| ArcticDEM | [ArcticDEM DEM strips, version s2s042, 2m](arcticdem/arcticdem-strips-s2s042-2m/README.md) | 26,350 | 2008-07-19 to 2025-11-24 |
| ArcticDEM | [ArcticDEM DEM strips, version s2s041, 2m](arcticdem/arcticdem-strips-s2s041-2m/README.md) | 606,436 | 2007-11-25 to 2024-12-31 |
| ArcticDEM | [ArcticDEM DEM mosaic v4.1, 2m](arcticdem/arcticdem-mosaics-v4-1-2m/README.md) | 9,126 | 2007-11-05 to 2021-11-09 |
| ArcticDEM | [ArcticDEM DEM mosaic v4.1, 10m](arcticdem/arcticdem-mosaics-v4-1-10m/README.md) | 2,485 | 2007-11-05 to 2021-11-09 |
| ArcticDEM | [ArcticDEM DEM mosaic v4.1, 32m](arcticdem/arcticdem-mosaics-v4-1-32m/README.md) | 2,485 | 2007-11-05 to 2021-11-09 |
| ArcticDEM | [ArcticDEM DEM mosaic v3.0, 2m](arcticdem/arcticdem-mosaics-v3-0-2m/README.md) | 9,228 | 2008-02-15 to 2017-09-10 |
| ArcticDEM | [ArcticDEM DEM mosaic v3.0, 10m](arcticdem/arcticdem-mosaics-v3-0-10m/README.md) | 2,488 | 2008-02-15 to 2017-09-10 |
| ArcticDEM | [ArcticDEM DEM mosaic v3.0, 32m](arcticdem/arcticdem-mosaics-v3-0-32m/README.md) | 2,488 | 2008-02-15 to 2017-09-10 |
| REMA | [REMA DEM strips, version s2s042, 2m](rema/rema-strips-s2s042-2m/README.md) | 23,449 | 2007-12-25 to 2026-01-01 |
| REMA | [REMA DEM strips, version s2s041, 2m](rema/rema-strips-s2s041-2m/README.md) | 443,853 | 2007-11-27 to 2025-01-01 |
| REMA | [REMA DEM mosaic v2.0, 2m](rema/rema-mosaics-v2-0-2m/README.md) | 5,800 | 2007-11-27 to 2021-10-26 |
| REMA | [REMA DEM mosaic v2.0, 10m](rema/rema-mosaics-v2-0-10m/README.md) | 1,523 | 2007-11-27 to 2021-10-26 |
| REMA | [REMA DEM mosaic v2.0, 32m](rema/rema-mosaics-v2-0-32m/README.md) | 1,523 | 2007-11-27 to 2021-10-26 |
| EarthDEM | [EarthDEM DEM strips, version s2s041, 2m](earthdem/earthdem-strips-s2s041-2m/README.md) | 4,730 | 2008-02-08 to 2021-11-04 |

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

### Resolutions

Strips exist at 2 m only. Mosaics come at 2 m (50 by 50 km subtiles) and as reduced-resolution
10 m and 32 m versions (100 by 100 km tiles) of the same surface. PGC also makes 100 m, 500 m and
1 km whole-domain mosaics; they are not in its STAC, so they are not indexed here.

## How this catalog stays current

A daily job compares the ETags of the per-cell STAC catalogs in PGC's bucket with the last sync
and rebuilds only what changed. Each collection's `updated` is when its index or another file hosted for it (such as its overview) last
changed.
See the [source repository's README](https://github.com/portolan-mirrors/pgc-dems#how-this-mirror-stays-current).

## Licence and acknowledgement

CC BY 4.0, [legal code](https://creativecommons.org/licenses/by/4.0/legalcode). PGC's [acknowledgement policy](https://www.pgc.umn.edu/guides/user-services/acknowledgement-policy/) requires these
statements in any published work:

- ArcticDEM: "DEMs provided by the Polar Geospatial Center under NSF-OPP awards 1043681, 1559691, 1542736, 1810976, and 2129685."
- REMA: "DEMs provided by the Byrd Polar and Climate Research Center and the Polar Geospatial Center under NSF-OPP awards 1043681, 1542736, 1543501, 1559691, 1810976, and 2129685."
- PGC services, including data access: "Geospatial support for this work provided by the Polar Geospatial Center under NSF-OPP awards 1043681, 1559691, 2129685, and 2434541."

The policy gives no separate statement for EarthDEM. Each collection README has the dataset
citation. For figures: "DEM(s) created by the Polar Geospatial Center from Vantor imagery."

## Maintainer

[Portolan Mirrors](https://source.coop/portolan-mirrors/pgc-dems), nissim@radiant.earth. The catalog is built from the [source repository](https://github.com/portolan-mirrors/pgc-dems).
Report problems in its [issue tracker](https://github.com/portolan-mirrors/pgc-dems/issues).
