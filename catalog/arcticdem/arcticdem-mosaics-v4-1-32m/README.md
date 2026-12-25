# ArcticDEM DEM mosaic v4.1, 32m

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v4-1-32m/collection.json) · [Source repository](https://github.com/portolan-mirrors/pgc-dems) · [Report a problem](https://github.com/portolan-mirrors/pgc-dems/issues) · [Hosting repository](https://source.coop/portolan-mirrors/pgc-dems)

> Agents and scripts: read [AGENTS.md](AGENTS.md) first. It has the column quirks and
> queries that were run against the published files.

An index of the 2,485 tiles of the ArcticDEM DEM mosaic v4.1 at 32m, one row per tile, as STAC-GeoParquet. A mosaic tile combines many strip DEMs of different dates into one surface (median-style method). Each row links the files in PGC's public AWS bucket (19,880 files, 128 GB); nothing is copied. The index is split into one file. Query it at `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v4-1-32m/index/tiles.parquet`.

## What the data is

Each row is one 100 by 100 km tile in NSIDC Sea Ice Polar Stereographic North (EPSG:3413), with heights in metres above the WGS84 ellipsoid.
Ids follow `<supertile>_<resolution>_<version>`. Each row links `dem`, `hillshade`, `mad`, `count`, `mindate`, `maxdate`, `datamask`, `metadata`
(see `assets` in [collection.json](collection.json) for what each is).

Mosaic v4.1 was released in July 2023 (median-style method). The 32m tiles are a reduced-resolution version of the 2 m surface, for regional work. How strips, mosaics, versions and resolutions relate is in the [catalog README](../../README.md#strips-and-mosaics).

## Quickstart

The whole domain at 32 m: how many tiles and DEM bytes a full download takes, and the tiles built from the most unique stereo pairs, where the `count` and `mad` rasters say the most:

```sql
INSTALL httpfs; LOAD httpfs;
SET s3_region = 'us-west-2';
SELECT count(*) AS tiles, round(sum(assets.dem."file:size") / 1e9, 2) AS dem_gb,
       min(start_datetime) AS first_strip, max(end_datetime) AS last_strip
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v4-1-32m/index/tiles.parquet');
```

```sql
INSTALL httpfs; LOAD httpfs;
SET s3_region = 'us-west-2';
SELECT id, "pgc:num_components" AS pairs, assets.count.href AS count_cog, assets.mad.href AS mad_cog
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v4-1-32m/index/tiles.parquet')
ORDER BY pairs DESC LIMIT 5;
```

Open any linked COG with GDAL, rasterio or another COG reader. PGC's bucket allows anonymous
reads, range requests and cross-origin requests from any origin.

## Checksums

Of the 19,880 files this collection links (128 GB), 14,162 carry
an MD5 `file:checksum` (11 GB); the rest are multipart objects with only
`file:size`. The [project README](../README.md#checksums) explains why.

## Visuals

- **Shaded relief tinted by elevation** (default)

Each style's description is the `description` of its asset with the `style` role in [collection.json](collection.json).

## Schema

One row per PGC item, in [stac-geoparquet](https://github.com/stac-utils/stac-geoparquet) form,
with 31 columns. Their names, types and descriptions are in `table:columns`
of [collection.json](collection.json); the [project README](../README.md#columns) describes them
once for all mosaics. Every column has a value in all 2,485 rows.

## Partitions

| Partition | Rows | First | Last | File |
|---|---:|---|---|---|
| all tiles | 2,485 | 2007-11-05 | 2021-11-09 | [tiles.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v4-1-32m/index/tiles.parquet) (5.1 MB) |

## Known limitations

- Alaska strips acquired from June 2022 on are not public, because of the licence of the source imagery (EOCL).

The limits all mosaics share are in the [project README](../README.md#uses-and-limits).

## Provenance

Built from every item JSON under PGC's [static STAC catalog](https://pgc-opendata-dems.s3.us-west-2.amazonaws.com/arcticdem/mosaics/v4.1/32m.json) for this
collection (2,485 items; the newest `published` date is 2023-07-19), by the
method in the [project README](../README.md#provenance). A [daily job](https://github.com/portolan-mirrors/pgc-dems/blob/main/.github/workflows/sync.yml)
rebuilds the cells PGC changes; this collection's index or another file hosted for it (such
as its overview) last changed on 2026-12-25.

## Licence and citation

CC BY 4.0 ([legal code](https://creativecommons.org/licenses/by/4.0/legalcode)). Acknowledge PGC in any published work with: "DEMs provided by the Polar Geospatial Center under NSF-OPP awards 1043681, 1559691, 1542736, 1810976, and 2129685."
The [project README](../README.md#licence-and-citation) has the rest of PGC's acknowledgement
policy. Cite:

> Porter, C., Howat, I., Noh, M.J., Husby, E., Khuvis, S., Danish, E., Tomko, K., Gardiner, J., Negrete, A., Yadav, B., Klassen, J., Kelleher, C., Cloutier, M., Bakker, J., Enos, J., Arnold, G., Bauer, G., and Morin, P., 2023, “ArcticDEM – Mosaics, Version 4.1”, https://doi.org/10.7910/DVN/3VDC4W, Harvard Dataverse, V1, [Date Accessed].

Contact for this catalog: nissim@radiant.earth.
