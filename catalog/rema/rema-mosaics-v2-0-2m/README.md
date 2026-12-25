# REMA DEM mosaic v2.0, 2m

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/pgc-dems/rema/rema-mosaics-v2-0-2m/collection.json) · [Source repository](https://github.com/portolan-mirrors/pgc-dems) · [Report a problem](https://github.com/portolan-mirrors/pgc-dems/issues) · [Hosting repository](https://source.coop/portolan-mirrors/pgc-dems)

> Agents and scripts: read [AGENTS.md](AGENTS.md) first. It has the column quirks and
> queries that were run against the published files.

An index of the 5,800 tiles of the REMA DEM mosaic v2.0 at 2m, one row per tile, as STAC-GeoParquet. A mosaic tile combines many strip DEMs of different dates into one surface (median-style method). Each row links the files in PGC's public AWS bucket (40,600 files, 9.2 TB); nothing is copied. The index is split into one file. Query it at `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/rema/rema-mosaics-v2-0-2m/index/tiles.parquet`.

## What the data is

Each row is one 50 by 50 km subtile in Antarctic Polar Stereographic (EPSG:3031), with heights in metres above the WGS84 ellipsoid.
Ids follow `<supertile>_<subtile>_<resolution>_<version>`. Each row links `dem`, `hillshade`, `mad`, `count`, `mindate`, `maxdate`, `metadata`
(see `assets` in [collection.json](collection.json) for what each is).

Mosaic v2.0 was released in October 2022 (median-style method). The 2m tiles are the full-resolution surface. How strips, mosaics, versions and resolutions relate is in the [catalog README](../../README.md#strips-and-mosaics).

## Quickstart

The 2 m subtiles over Thwaites Glacier, with the date span of the strips merged into each and the URL of its `mad` raster (median absolute deviation):

```sql
INSTALL httpfs; LOAD httpfs; INSTALL spatial; LOAD spatial;
SET s3_region = 'us-west-2';
SET TimeZone = 'UTC';
SELECT id, start_datetime::DATE AS first_strip, end_datetime::DATE AS last_strip,
       assets.mad.href AS mad_cog
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/rema/rema-mosaics-v2-0-2m/index/tiles.parquet')
WHERE ST_DWithin(geometry, ST_Point(-106.8, -75.5), 0.5)
ORDER BY id;
```

Open any linked COG with GDAL, rasterio or another COG reader. PGC's bucket allows anonymous
reads, range requests and cross-origin requests from any origin.

## Checksums

Of the 40,600 files this collection links (9.2 TB), 18,639 carry
an MD5 `file:checksum` (93 GB); the rest are multipart objects with only
`file:size`. The [project README](../README.md#checksums) explains why.

## Visuals

- **Shaded relief tinted by elevation** (default)

Each style's description is the `description` of its asset with the `style` role in [collection.json](collection.json).

## Schema

One row per PGC item, in [stac-geoparquet](https://github.com/stac-utils/stac-geoparquet) form,
with 31 columns. Their names, types and descriptions are in `table:columns`
of [collection.json](collection.json); the [project README](../README.md#columns) describes them
once for all mosaics. Every column has a value in all 5,800 rows.

## Partitions

| Partition | Rows | First | Last | File |
|---|---:|---|---|---|
| all tiles | 5,800 | 2007-11-27 | 2021-10-26 | [tiles.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/rema/rema-mosaics-v2-0-2m/index/tiles.parquet) (5.3 MB) |

## Known limitations

- None measured: every asset href in the 5,800 rows is an object in PGC's bucket, and every row has its projection fields.

The limits all mosaics share are in the [project README](../README.md#uses-and-limits).

## Provenance

Built from every item JSON under PGC's [static STAC catalog](https://pgc-opendata-dems.s3.us-west-2.amazonaws.com/rema/mosaics/v2.0/2m.json) for this
collection (5,800 items; the newest `published` date is 2022-10-19), by the
method in the [project README](../README.md#provenance). A [daily job](https://github.com/portolan-mirrors/pgc-dems/blob/main/.github/workflows/sync.yml)
rebuilds the cells PGC changes; this collection's index or another file hosted for it (such
as its overview) last changed on 2026-12-25.

## Licence and citation

CC BY 4.0 ([legal code](https://creativecommons.org/licenses/by/4.0/legalcode)). Acknowledge PGC in any published work with: "DEMs provided by the Byrd Polar and Climate Research Center and the Polar Geospatial Center under NSF-OPP awards 1043681, 1542736, 1543501, 1559691, 1810976, and 2129685."
The [project README](../README.md#licence-and-citation) has the rest of PGC's acknowledgement
policy. Cite:

> Howat, Ian, et al., 2022, “The Reference Elevation Model of Antarctica – Mosaics, Version 2”, https://doi.org/10.7910/DVN/EBW8UC, Harvard Dataverse, V1, [Date Accessed].

Contact for this catalog: nissim@radiant.earth.
