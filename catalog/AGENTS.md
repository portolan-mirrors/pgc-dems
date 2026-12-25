# AGENTS.md: PGC open DEMs (ArcticDEM, REMA, EarthDEM)

Guidance for agents and scripts. Every number here is measured from the published indexes by
`tools/compute_stats.py`, and every query below runs in CI against the published files.

## What this catalog holds

The root is <https://data.source.coop/portolan-mirrors/pgc-dems/catalog.json>. It indexes the 14 collections of the Polar
Geospatial Center's STAC (<https://pgc-opendata-dems.s3.us-west-2.amazonaws.com/pgc-data-stac.json>): one row per publisher STAC item, as STAC-GeoParquet.
The DEM COGs are not copied; each row's `assets` link them in PGC's public bucket
(`s3://pgc-opendata-dems`, us-west-2, anonymous reads, CORS open).

| Collection | Kind | Version | Resolution | Rows | Index |
|---|---|---|---|---:|---|
| [`arcticdem-strips-s2s042-2m`](arcticdem/arcticdem-strips-s2s042-2m/AGENTS.md) | strips | s2s042 | 2m | 26,350 | `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s042-2m/index/year=*/items.parquet` |
| [`arcticdem-strips-s2s041-2m`](arcticdem/arcticdem-strips-s2s041-2m/AGENTS.md) | strips | s2s041 | 2m | 606,436 | `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s041-2m/index/year=*/items.parquet` |
| [`arcticdem-mosaics-v4-1-2m`](arcticdem/arcticdem-mosaics-v4-1-2m/AGENTS.md) | mosaics | v4.1 | 2m | 9,126 | `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v4-1-2m/index/tiles.parquet` |
| [`arcticdem-mosaics-v4-1-10m`](arcticdem/arcticdem-mosaics-v4-1-10m/AGENTS.md) | mosaics | v4.1 | 10m | 2,485 | `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v4-1-10m/index/tiles.parquet` |
| [`arcticdem-mosaics-v4-1-32m`](arcticdem/arcticdem-mosaics-v4-1-32m/AGENTS.md) | mosaics | v4.1 | 32m | 2,485 | `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v4-1-32m/index/tiles.parquet` |
| [`arcticdem-mosaics-v3-0-2m`](arcticdem/arcticdem-mosaics-v3-0-2m/AGENTS.md) | mosaics | v3.0 | 2m | 9,228 | `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v3-0-2m/index/tiles.parquet` |
| [`arcticdem-mosaics-v3-0-10m`](arcticdem/arcticdem-mosaics-v3-0-10m/AGENTS.md) | mosaics | v3.0 | 10m | 2,488 | `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v3-0-10m/index/tiles.parquet` |
| [`arcticdem-mosaics-v3-0-32m`](arcticdem/arcticdem-mosaics-v3-0-32m/AGENTS.md) | mosaics | v3.0 | 32m | 2,488 | `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v3-0-32m/index/tiles.parquet` |
| [`rema-strips-s2s042-2m`](rema/rema-strips-s2s042-2m/AGENTS.md) | strips | s2s042 | 2m | 23,449 | `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s042-2m/index/year=*/items.parquet` |
| [`rema-strips-s2s041-2m`](rema/rema-strips-s2s041-2m/AGENTS.md) | strips | s2s041 | 2m | 443,853 | `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s041-2m/index/year=*/items.parquet` |
| [`rema-mosaics-v2-0-2m`](rema/rema-mosaics-v2-0-2m/AGENTS.md) | mosaics | v2.0 | 2m | 5,800 | `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/rema/rema-mosaics-v2-0-2m/index/tiles.parquet` |
| [`rema-mosaics-v2-0-10m`](rema/rema-mosaics-v2-0-10m/AGENTS.md) | mosaics | v2.0 | 10m | 1,523 | `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/rema/rema-mosaics-v2-0-10m/index/tiles.parquet` |
| [`rema-mosaics-v2-0-32m`](rema/rema-mosaics-v2-0-32m/AGENTS.md) | mosaics | v2.0 | 32m | 1,523 | `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/rema/rema-mosaics-v2-0-32m/index/tiles.parquet` |
| [`earthdem-strips-s2s041-2m`](earthdem/earthdem-strips-s2s041-2m/AGENTS.md) | strips | s2s041 | 2m | 4,730 | `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/earthdem/earthdem-strips-s2s041-2m/index/year=*/items.parquet` |

Strips are dated DEMs from one stereo pair each: use them for change over time. Mosaics are one
seamless surface per version and resolution: use them for terrain. A project's two strip releases
cover different periods (s2s042 adds mostly recent strips), so query both for a full record.

## How to read it

DuckDB reads the indexes directly. Over s3, set the region; no credentials are needed:

```sql
INSTALL httpfs; LOAD httpfs;
SET s3_region = 'us-west-2';
SELECT count(*) AS strips, min(datetime) AS first, max(datetime) AS last
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s041-2m/index/year=*/items.parquet', hive_partitioning = true);
```

Each collection's AGENTS.md has recipes for what that release, resolution and project is used
for; the [ArcticDEM s2s041](arcticdem/arcticdem-strips-s2s041-2m/AGENTS.md) guide has a quality
filter and the [REMA 32 m](rema/rema-mosaics-v2-0-32m/AGENTS.md) guide a point query. To read an elevation, take `assets.dem.href` from a row and open the COG with GDAL or
rasterio. It is in its project's CRS (polar stereographic for ArcticDEM and REMA, the strip's UTM
zone for EarthDEM), so transform your point first.

## Join keys

A mosaic tile's `pgc:pairname_ids` (a list) names the stereo pairs whose strips built it; a strip's
`pgc:pairname` names its pair. Neither side is unique: a pair yields several strip segments, and a
pair feeds several tiles. Most pairs named by ArcticDEM mosaic v4.1 have strips in s2s041:

```sql
INSTALL httpfs; LOAD httpfs;
SET s3_region = 'us-west-2';
WITH m AS (SELECT DISTINCT unnest("pgc:pairname_ids") AS pair
           FROM read_parquet('https://data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v4-1-32m/index/tiles.parquet')),
     s AS (SELECT DISTINCT "pgc:pairname" AS pair
           FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s041-2m/index/year=*/items.parquet', hive_partitioning = false))
SELECT count(*) AS mosaic_pairs, count(*) FILTER (WHERE pair IN (SELECT pair FROM s)) AS with_strips
FROM m;
```

<!-- Most pairs named by ArcticDEM mosaic v4.1 have strips in s2s041:
INSTALL httpfs; LOAD httpfs;
SET s3_region = 'us-west-2';
WITH m AS (SELECT DISTINCT unnest("pgc:pairname_ids") AS pair
           FROM read_parquet('https://data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v4-1-32m/index/tiles.parquet')),
     s AS (SELECT DISTINCT "pgc:pairname" AS pair
           FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s041-2m/index/year=*/items.parquet', hive_partitioning = false))
SELECT count(*) FROM m HAVING count(*) FILTER (WHERE pair IN (SELECT pair FROM s)) * 2 <= count(*)
-->

Mosaic versions of one project and resolution share a tile grid, so `pgc:tile` joins their tiles
(the [ArcticDEM v3.0 2 m](arcticdem/arcticdem-mosaics-v3-0-2m/AGENTS.md) guide compares v3.0
with v4.1 that way), and `pgc:supertile` names the same 100 by 100 km cell at every mosaic
resolution of a project. Aggregates compare across collections too, for example strip counts by
`year` in the [ArcticDEM s2s042](arcticdem/arcticdem-strips-s2s042-2m/AGENTS.md) guide. Rows of
different releases or resolutions are different products, not duplicates.

## Quirks that produce silently wrong answers

- Heights are metres above the WGS84 ellipsoid, not above sea level.
- The COGs are in polar stereographic CRSs (ArcticDEM EPSG:3413, REMA EPSG:3031), and EarthDEM in
  UTM; the index geometries are in OGC:CRS84. Sample a COG at a lon/lat only after transforming it.
- A footprint that crosses the antimeridian is a MultiPolygon split at 180 degrees, and its `bbox`
  spans -180 to 180: a bbox filter alone selects it everywhere along its latitude band.
- `file:checksum` exists only for files S3 stored as one part. Most large COGs have none, and a
  missing checksum is not a missing file.
- Collection ids here use a hyphen where PGC's STAC API ids have a dot
  (`arcticdem-mosaics-v4-1-2m` is PGC's `arcticdem-mosaics-v4.1-2m`). The `collection` column
  keeps PGC's id.
- Strip partitions are by the year of `datetime`; with `hive_partitioning = true` DuckDB adds a
  `year` column. Mosaic indexes are one file, `index/tiles.parquet`.

## Structure

Assets and structural links resolve relative to the object that carries them. Strip collections
group their year items in decade subcatalogs (`2010s/year-2015/year-2015.json`); each item's `data`
asset is that year's partition.
