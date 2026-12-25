# ArcticDEM DEM mosaic v4.1, 2m

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v4-1-2m/collection.json) · [Source repository](https://github.com/portolan-mirrors/pgc-dems) · [Report a problem](https://github.com/portolan-mirrors/pgc-dems/issues) · [Hosting repository](https://source.coop/portolan-mirrors/pgc-dems)

> Agents and scripts: read [AGENTS.md](AGENTS.md) first. It has the column quirks and
> queries that were run against the published files.

An index of the 9,126 tiles of the ArcticDEM DEM mosaic v4.1 at 2m, one row per tile, as STAC-GeoParquet. A mosaic tile combines many strip DEMs of different dates into one surface (median-style method). Each row links the files in PGC's public AWS bucket (73,008 files, 17.7 TB); nothing is copied. The index is split into one file. Query it at `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v4-1-2m/index/tiles.parquet`.

## What the data is

Each row is one 50 by 50 km subtile in NSIDC Sea Ice Polar Stereographic North (EPSG:3413), with heights in metres above the WGS84 ellipsoid.
Ids follow `<supertile>_<subtile>_<resolution>_<version>`. Each row links `dem`, `hillshade`, `mad`, `count`, `mindate`, `maxdate`, `datamask`, `metadata`
(see `assets` in [collection.json](collection.json) for what each is).

Mosaic v4.1 was released in July 2023 (median-style method). The 2m tiles are the full-resolution surface. How strips, mosaics, versions and resolutions relate is in the [catalog README](../../README.md#strips-and-mosaics).

## Quickstart

The tiles that cover a point, with the URL of each DEM COG:

```sql
INSTALL httpfs; LOAD httpfs; INSTALL spatial; LOAD spatial;
SET s3_region = 'us-west-2';
SELECT id, "pgc:num_components" AS pairs, assets.dem.href AS dem
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v4-1-2m/index/tiles.parquet')
WHERE ST_Intersects(geometry, ST_Point(-38.46, 72.58));
```

The 2 m subtiles of the supertile at that point, and the size of each DEM, to plan a download:

```sql
INSTALL httpfs; LOAD httpfs; INSTALL spatial; LOAD spatial;
SET s3_region = 'us-west-2';
WITH s AS (SELECT "pgc:supertile" AS st FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v4-1-2m/index/tiles.parquet')
           WHERE ST_Intersects(geometry, ST_Point(-38.46, 72.58)) LIMIT 1)
SELECT id, round(assets.dem."file:size" / 1e9, 2) AS dem_gb
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v4-1-2m/index/tiles.parquet') WHERE "pgc:supertile" = (SELECT st FROM s) ORDER BY id;
```

Open any linked COG with GDAL, rasterio or another COG reader. PGC's bucket allows anonymous
reads, range requests and cross-origin requests from any origin.

## Checksums

Of the 73,008 files this collection links (17.7 TB), 26,536 carry
an MD5 `file:checksum` (91 GB); the rest are multipart objects with only
`file:size`. The [project README](../README.md#checksums) explains why.

## Visuals

- **Shaded relief tinted by elevation** (default)

Each style's description is the `description` of its asset with the `style` role in [collection.json](collection.json).

## Schema

One row per PGC item, in [stac-geoparquet](https://github.com/stac-utils/stac-geoparquet) form,
with 31 columns. Their names, types and descriptions are in `table:columns`
of [collection.json](collection.json); the [project README](../README.md#columns) describes them
once for all mosaics. Every column has a value in all 9,126 rows.

## Partitions

| Partition | Rows | First | Last | File |
|---|---:|---|---|---|
| all tiles | 9,126 | 2007-11-05 | 2021-11-09 | [tiles.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v4-1-2m/index/tiles.parquet) (8.4 MB) |

## Known limitations

- Alaska strips acquired from June 2022 on are not public, because of the licence of the source imagery (EOCL).

The limits all mosaics share are in the [project README](../README.md#uses-and-limits).

## Provenance

Built from every item JSON under PGC's [static STAC catalog](https://pgc-opendata-dems.s3.us-west-2.amazonaws.com/arcticdem/mosaics/v4.1/2m.json) for this
collection (9,126 items; the newest `published` date is 2023-07-19), by the
method in the [project README](../README.md#provenance). A [daily job](https://github.com/portolan-mirrors/pgc-dems/blob/main/.github/workflows/sync.yml)
rebuilds the cells PGC changes; this collection's index or another file hosted for it (such
as its overview) last changed on 2026-12-25.

## Licence and citation

CC BY 4.0 ([legal code](https://creativecommons.org/licenses/by/4.0/legalcode)). Acknowledge PGC in any published work with: "DEMs provided by the Polar Geospatial Center under NSF-OPP awards 1043681, 1559691, 1542736, 1810976, and 2129685."
The [project README](../README.md#licence-and-citation) has the rest of PGC's acknowledgement
policy. Cite:

> Porter, C., Howat, I., Noh, M.J., Husby, E., Khuvis, S., Danish, E., Tomko, K., Gardiner, J., Negrete, A., Yadav, B., Klassen, J., Kelleher, C., Cloutier, M., Bakker, J., Enos, J., Arnold, G., Bauer, G., and Morin, P., 2023, “ArcticDEM – Mosaics, Version 4.1”, https://doi.org/10.7910/DVN/3VDC4W, Harvard Dataverse, V1, [Date Accessed].

Contact for this catalog: nissim@radiant.earth.
