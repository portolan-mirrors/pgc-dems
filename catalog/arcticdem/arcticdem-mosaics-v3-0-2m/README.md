# ArcticDEM DEM mosaic v3.0, 2m

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v3-0-2m/collection.json) · [Source repository](https://github.com/portolan-mirrors/pgc-dems) · [Report a problem](https://github.com/portolan-mirrors/pgc-dems/issues) · [Hosting repository](https://source.coop/portolan-mirrors/pgc-dems)

> Agents and scripts: read [AGENTS.md](AGENTS.md) first. It has the column quirks and
> queries that were run against the published files.

An index of the 9,228 tiles of the ArcticDEM DEM mosaic v3.0 at 2m, one row per tile, as STAC-GeoParquet. A mosaic tile combines many strip DEMs of different dates into one surface (manual selection method). Each row links the files in PGC's public AWS bucket (27,684 files, 17.0 TB); nothing is copied. The index is split into one file. Query it at `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v3-0-2m/index/tiles.parquet`.

## What the data is

Each row is one mosaic tile in NSIDC Sea Ice Polar Stereographic North (EPSG:3413): the DEM in metres above the WGS84
ellipsoid, plus the auxiliary rasters PGC provides for the version. The naming key is
`<supertile>_<subtile>_<resolution>_<version>`. The tiles of this collection link these files from
`assets` (descriptions from PGC's guide): `dem` (32-bit elevation; 9,228 rows), `browse` (10 m hillshade; 9,228 rows), `metadata` (`*_meta.txt` text file; 9,228 rows). Tiles are
50 by 50 km subtiles.

Mosaic v3.0 was released in September 2018 (manual selection method). PGC still serves it beside v4.1. The 2m tiles are the full-resolution surface. How strips, mosaics, versions and resolutions relate is in the [catalog README](../../README.md#strips-and-mosaics).

## Quickstart

The tiles that cover a point, with the URL of each DEM COG:

```sql
INSTALL httpfs; LOAD httpfs; INSTALL spatial; LOAD spatial;
SET s3_region = 'us-west-2';
SELECT id, "pgc:num_components" AS dems, assets.dem.href AS dem
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v3-0-2m/index/tiles.parquet')
WHERE ST_Intersects(geometry, ST_Point(-38.46, 72.58));
```

The 2 m subtiles of the supertile at that point, and the size of each DEM, to plan a download:

```sql
INSTALL httpfs; LOAD httpfs; INSTALL spatial; LOAD spatial;
SET s3_region = 'us-west-2';
WITH s AS (SELECT "pgc:supertile" AS st FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v3-0-2m/index/tiles.parquet')
           WHERE ST_Intersects(geometry, ST_Point(-38.46, 72.58)) LIMIT 1)
SELECT id, round(assets.dem."file:size" / 1e9, 2) AS dem_gb
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v3-0-2m/index/tiles.parquet') WHERE "pgc:supertile" = (SELECT st FROM s) ORDER BY id;
```

Open any linked COG with GDAL, rasterio or another COG reader. PGC's bucket allows anonymous
reads, range requests and cross-origin requests from any origin.

## Checksums

Of the 27,684 files this collection links (17.0 TB), 10,237 carry
an MD5 `file:checksum` (3 GB); the rest are multipart objects with only
`file:size`. The [project README](../README.md#checksums) explains why.

## Visuals

- **Shaded relief tinted by elevation** (default): The mosaic's overview COG: multidirectional hillshade of the mosaic, tinted by height above the WGS84 ellipsoid from dark blue at sea level through grey to yellow at the highest ground (a cividis-like ramp). Needs maplibre-cog-protocol for cog:// sources.

## Schema

One row per PGC item, in [stac-geoparquet](https://github.com/stac-utils/stac-geoparquet) form.
Each column's description is in `table:columns` of [collection.json](collection.json) and in the
[project README](../README.md#columns). The columns of this index, and how many of its
9,228 rows give each a value:

| Column | Type | Rows with a value |
|---|---|---:|
| `assets` | `struct` | 9,228 |
| `bbox` | `struct` | 9,228 |
| `collection` | `string` | 9,228 |
| `geometry` | `geometry` | 9,228 |
| `id` | `string` | 9,228 |
| `links` | `list<struct>` | 9,228 |
| `stac_extensions` | `list<string>` | 9,228 |
| `stac_version` | `string` | 9,228 |
| `type` | `string` | 9,228 |
| `constellation` | `string` | 9,228 |
| `created` | `timestamp with time zone` | 9,228 |
| `datetime` | `timestamp with time zone` | 9,228 |
| `description` | `string` | 9,228 |
| `end_datetime` | `timestamp with time zone` | 9,228 |
| `gsd` | `int64` | 9,228 |
| `license` | `string` | 9,228 |
| `pgc:data_perc` | `double` | 9,228 |
| `pgc:num_components` | `int64` | 9,228 |
| `pgc:pairname_ids` | `list<string>` | 9,228 |
| `pgc:release_version` | `string` | 9,228 |
| `pgc:supertile` | `string` | 9,228 |
| `pgc:tile` | `string` | 9,228 |
| `proj:bbox` | `list<double>` | 9,228 |
| `proj:centroid` | `struct` | 9,228 |
| `proj:code` | `string` | 9,228 |
| `proj:geometry` | `geometry` | 9,228 |
| `proj:shape` | `list<int64>` | 9,228 |
| `proj:transform` | `list<double>` | 9,228 |
| `published` | `timestamp with time zone` | 9,228 |
| `start_datetime` | `timestamp with time zone` | 9,228 |
| `title` | `string` | 9,228 |

## Partitions

| Partition | Rows | First | Last | File |
|---|---:|---|---|---|
| all tiles | 9,228 | 2008-02-15 | 2017-09-10 | [tiles.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v3-0-2m/index/tiles.parquet) (2.7 MB) |

## Known limitations

The limits every mosaic collection shares, and its suitable and unsuitable uses, are in
the [project README](../README.md#uses-and-limits). Specific to this collection:

- Alaska strips acquired from June 2022 on are not public, because of the licence of the source imagery (EOCL).

## Provenance

Built from every item JSON under PGC's [static STAC catalog](https://pgc-opendata-dems.s3.us-west-2.amazonaws.com/arcticdem/mosaics/v3.0/2m.json) for this
collection (9,228 items; the newest `published` date is 2018-09-09).
The method, and the two repairs made to PGC's items, are in the
[project README](../README.md#provenance).

## How this catalog stays current

A [daily job](https://github.com/portolan-mirrors/pgc-dems/blob/main/.github/workflows/sync.yml) compares PGC's per-cell catalog ETags
with the last sync and rebuilds only the cells that changed. This collection's index last changed
on 2026-12-25 (its `updated`).

## Licence, acknowledgement and citation

CC BY 4.0 ([legal code](https://creativecommons.org/licenses/by/4.0/legalcode)). PGC's [acknowledgement policy](https://www.pgc.umn.edu/guides/user-services/acknowledgement-policy/) requires an
acknowledgement in any published work. For these DEMs:

> DEMs provided by the Polar Geospatial Center under NSF-OPP awards 1043681, 1559691, 1542736, 1810976, and 2129685.

For any data access through PGC:

> Geospatial support for this work provided by the Polar Geospatial Center under NSF-OPP awards 1043681, 1559691, 2129685, and 2434541.

For figures, the policy asks for: "DEM(s) created by the Polar Geospatial Center from Vantor imagery." Citation:

PGC's products guide gives no citation for v3.0. Its citation for release v4.1 is below; name v3.0 where you use it:

> Porter, C., Howat, I., Noh, M.J., Husby, E., Khuvis, S., Danish, E., Tomko, K., Gardiner, J., Negrete, A., Yadav, B., Klassen, J., Kelleher, C., Cloutier, M., Bakker, J., Enos, J., Arnold, G., Bauer, G., and Morin, P., 2023, “ArcticDEM – Mosaics, Version 4.1”, https://doi.org/10.7910/DVN/3VDC4W, Harvard Dataverse, V1, [Date Accessed].

Contact for this catalog: nissim@radiant.earth.
