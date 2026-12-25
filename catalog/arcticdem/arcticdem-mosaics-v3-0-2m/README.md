# ArcticDEM DEM mosaic v3.0, 2m

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v3-0-2m/collection.json) · [Source repository](https://github.com/portolan-mirrors/pgc-dems) · [Report a problem](https://github.com/portolan-mirrors/pgc-dems/issues) · [Hosting repository](https://source.coop/portolan-mirrors/pgc-dems)

> Agents and scripts: read [AGENTS.md](AGENTS.md) first. It has the column quirks and
> queries that were run against the published files.

An index of the 9,228 tiles of the ArcticDEM DEM mosaic v3.0 at 2m, one row per tile, as STAC-GeoParquet. A mosaic tile combines many strip DEMs of different dates into one surface (manual selection method). Each row links the files in PGC's public AWS bucket (27,684 files, 17.0 TB); nothing is copied. The index is split into one file. Query it at `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v3-0-2m/index/tiles.parquet`.

## What the data is

Each row is one 50 by 50 km subtile in NSIDC Sea Ice Polar Stereographic North (EPSG:3413), with heights in metres above the WGS84 ellipsoid.
Ids follow `<supertile>_<subtile>_<resolution>_<version>`. Each row links `dem`, `browse`, `metadata`
(see `assets` in [collection.json](collection.json) for what each is).

Mosaic v3.0 was released in September 2018 (manual selection method). PGC still serves it beside v4.1. The 2m tiles are the full-resolution surface. How strips, mosaics, versions and resolutions relate is in the [catalog README](../../README.md#strips-and-mosaics).

## Quickstart

v3.0 beside v4.1 for the supertiles around a point: how many unique stereo pairs each version merged into each subtile (a join on `pgc:tile` across the two mosaic versions):

```sql
INSTALL httpfs; LOAD httpfs; INSTALL spatial; LOAD spatial;
SET s3_region = 'us-west-2';
WITH old AS (SELECT "pgc:supertile" AS st, "pgc:tile" AS tile, "pgc:num_components" AS v30
                  FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v3-0-2m/index/tiles.parquet') WHERE ST_DWithin(geometry, ST_Point(-38.46, 72.58), 1)),
     new AS (SELECT "pgc:tile" AS tile, "pgc:num_components" AS v41 FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v4-1-2m/index/tiles.parquet'))
SELECT st, tile, v30 AS v30_pairs, v41 AS v41_pairs FROM old LEFT JOIN new USING (tile) ORDER BY tile LIMIT 8;
```

Open any linked COG with GDAL, rasterio or another COG reader. PGC's bucket allows anonymous
reads, range requests and cross-origin requests from any origin.

## Checksums

Of the 27,684 files this collection links (17.0 TB), 10,237 carry
an MD5 `file:checksum` (3 GB); the rest are multipart objects with only
`file:size`. The [project README](../README.md#checksums) explains why.

## Visuals

- **Shaded relief tinted by elevation** (default)

Each style's description is the `description` of its asset with the `style` role in [collection.json](collection.json).

## Schema

One row per PGC item, in [stac-geoparquet](https://github.com/stac-utils/stac-geoparquet) form,
with 31 columns. Their names, types and descriptions are in `table:columns`
of [collection.json](collection.json); the [project README](../README.md#columns) describes them
once for all mosaics. Every column has a value in all 9,228 rows.

## Partitions

| Partition | Rows | First | Last | File |
|---|---:|---|---|---|
| all tiles | 9,228 | 2008-02-15 | 2017-09-10 | [tiles.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v3-0-2m/index/tiles.parquet) (2.7 MB) |

## Known limitations

- Alaska strips acquired from June 2022 on are not public, because of the licence of the source imagery (EOCL).

The limits all mosaics share are in the [project README](../README.md#uses-and-limits).

## Provenance

Built from every item JSON under PGC's [static STAC catalog](https://pgc-opendata-dems.s3.us-west-2.amazonaws.com/arcticdem/mosaics/v3.0/2m.json) for this
collection (9,228 items; the newest `published` date is 2018-09-09), by the
method in the [project README](../README.md#provenance). A [daily job](https://github.com/portolan-mirrors/pgc-dems/blob/main/.github/workflows/sync.yml)
rebuilds the cells PGC changes; this collection's index or another file hosted for it (such
as its overview) last changed on 2026-12-25.

## Licence and citation

CC BY 4.0 ([legal code](https://creativecommons.org/licenses/by/4.0/legalcode)). Acknowledge PGC in any published work with: "DEMs provided by the Polar Geospatial Center under NSF-OPP awards 1043681, 1559691, 1542736, 1810976, and 2129685."
The [project README](../README.md#licence-and-citation) has the rest of PGC's acknowledgement
policy. Cite:

PGC's products guide gives no citation for v3.0. Its citation for release v4.1 is below; name v3.0 where you use it:

> Porter, C., Howat, I., Noh, M.J., Husby, E., Khuvis, S., Danish, E., Tomko, K., Gardiner, J., Negrete, A., Yadav, B., Klassen, J., Kelleher, C., Cloutier, M., Bakker, J., Enos, J., Arnold, G., Bauer, G., and Morin, P., 2023, “ArcticDEM – Mosaics, Version 4.1”, https://doi.org/10.7910/DVN/3VDC4W, Harvard Dataverse, V1, [Date Accessed].

Contact for this catalog: nissim@radiant.earth.
