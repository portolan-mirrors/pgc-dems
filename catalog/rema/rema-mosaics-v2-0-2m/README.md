# REMA DEM mosaic v2.0, 2m

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/pgc-dems/rema/rema-mosaics-v2-0-2m/collection.json) · [Source repository](https://github.com/portolan-mirrors/pgc-dems) · [Report a problem](https://github.com/portolan-mirrors/pgc-dems/issues) · [Hosting repository](https://source.coop/portolan-mirrors/pgc-dems)

> Agents and scripts: read [AGENTS.md](AGENTS.md) first. It has the column quirks and
> queries that were run against the published files.

An index of the 5,800 tiles of the REMA DEM mosaic v2.0 at 2m, one row per tile, as STAC-GeoParquet. A mosaic tile combines many strip DEMs of different dates into one surface (median-style method). Each row links the files in PGC's public AWS bucket (40,600 files, 9.2 TB); nothing is copied. The index is split into one file. Query it at `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/rema/rema-mosaics-v2-0-2m/index/tiles.parquet`.

## What the data is

Each row is one mosaic tile in Antarctic Polar Stereographic (EPSG:3031): the DEM in metres above the WGS84
ellipsoid, plus the auxiliary rasters PGC provides for the version. The naming key is
`<supertile>_<subtile>_<resolution>_<version>`. The tiles of this collection link these files from
`assets` (descriptions from PGC's guide): `dem` (32-bit elevation; 5,800 rows), `hillshade` (10 m hillshade; 5,800 rows), `mad` (median absolute deviation of the contributing DEMs; 5,800 rows), `count` (number of contributing DEMs; 5,800 rows), `mindate` (earliest contributing date, in days since 2000-01-01; 5,800 rows), `maxdate` (latest contributing date, in days since 2000-01-01; 5,800 rows), `metadata` (`*_meta.txt` text file; 5,800 rows). Tiles are
50 by 50 km subtiles.

Mosaic v2.0 was released in October 2022 (median-style method). The 2m tiles are the full-resolution surface. How strips, mosaics, versions and resolutions relate is in the [catalog README](../../README.md#strips-and-mosaics).

## Quickstart

The tiles that cover a point, with the URL of each DEM COG:

```sql
INSTALL httpfs; LOAD httpfs; INSTALL spatial; LOAD spatial;
SET s3_region = 'us-west-2';
SELECT id, "pgc:num_components" AS dems, assets.dem.href AS dem
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/rema/rema-mosaics-v2-0-2m/index/tiles.parquet')
WHERE ST_Intersects(geometry, ST_Point(-85.62, -78.52));
```

The 2 m subtiles of the supertile at that point, and the size of each DEM, to plan a download:

```sql
INSTALL httpfs; LOAD httpfs; INSTALL spatial; LOAD spatial;
SET s3_region = 'us-west-2';
WITH s AS (SELECT "pgc:supertile" AS st FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/rema/rema-mosaics-v2-0-2m/index/tiles.parquet')
           WHERE ST_Intersects(geometry, ST_Point(-85.62, -78.52)) LIMIT 1)
SELECT id, round(assets.dem."file:size" / 1e9, 2) AS dem_gb
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/rema/rema-mosaics-v2-0-2m/index/tiles.parquet') WHERE "pgc:supertile" = (SELECT st FROM s) ORDER BY id;
```

Open any linked COG with GDAL, rasterio or another COG reader. PGC's bucket allows anonymous
reads, range requests and cross-origin requests from any origin.

## Checksums

Of the 40,600 files this collection links (9.2 TB), 18,639 carry
an MD5 `file:checksum` (93 GB); the rest are multipart objects with only
`file:size`. The [project README](../README.md#checksums) explains why.

## Visuals

- **Shaded relief tinted by elevation** (default): The mosaic's overview COG: multidirectional hillshade of the mosaic, tinted by height above the WGS84 ellipsoid from dark blue at sea level through grey to yellow at the highest ground (a cividis-like ramp). Needs maplibre-cog-protocol for cog:// sources.

## Schema

One row per PGC item, in [stac-geoparquet](https://github.com/stac-utils/stac-geoparquet) form.
Each column's description is in `table:columns` of [collection.json](collection.json) and in the
[project README](../README.md#columns). The columns of this index, and how many of its
5,800 rows give each a value:

| Column | Type | Rows with a value |
|---|---|---:|
| `assets` | `struct` | 5,800 |
| `bbox` | `struct` | 5,800 |
| `collection` | `string` | 5,800 |
| `geometry` | `geometry` | 5,800 |
| `id` | `string` | 5,800 |
| `links` | `list<struct>` | 5,800 |
| `stac_extensions` | `list<string>` | 5,800 |
| `stac_version` | `string` | 5,800 |
| `type` | `string` | 5,800 |
| `constellation` | `string` | 5,800 |
| `created` | `timestamp with time zone` | 5,800 |
| `datetime` | `timestamp with time zone` | 5,800 |
| `description` | `string` | 5,800 |
| `end_datetime` | `timestamp with time zone` | 5,800 |
| `gsd` | `int64` | 5,800 |
| `license` | `string` | 5,800 |
| `pgc:data_perc` | `double` | 5,800 |
| `pgc:num_components` | `int64` | 5,800 |
| `pgc:pairname_ids` | `list<string>` | 5,800 |
| `pgc:release_version` | `string` | 5,800 |
| `pgc:supertile` | `string` | 5,800 |
| `pgc:tile` | `string` | 5,800 |
| `proj:bbox` | `list<double>` | 5,800 |
| `proj:centroid` | `struct` | 5,800 |
| `proj:code` | `string` | 5,800 |
| `proj:geometry` | `geometry` | 5,800 |
| `proj:shape` | `list<int64>` | 5,800 |
| `proj:transform` | `list<double>` | 5,800 |
| `published` | `timestamp with time zone` | 5,800 |
| `start_datetime` | `timestamp with time zone` | 5,800 |
| `title` | `string` | 5,800 |

## Partitions

| Partition | Rows | First | Last | File |
|---|---:|---|---|---|
| all tiles | 5,800 | 2007-11-27 | 2021-10-26 | [tiles.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/rema/rema-mosaics-v2-0-2m/index/tiles.parquet) (5.3 MB) |

## Known limitations

The limits every mosaic collection shares, and its suitable and unsuitable uses, are in
the [project README](../README.md#uses-and-limits). Specific to this collection:

- None measured: every asset href in the 5,800 rows is an object in PGC's bucket, and every row has its projection fields.

## Provenance

Built from every item JSON under PGC's [static STAC catalog](https://pgc-opendata-dems.s3.us-west-2.amazonaws.com/rema/mosaics/v2.0/2m.json) for this
collection (5,800 items; the newest `published` date is 2022-10-19).
The method, and the two repairs made to PGC's items, are in the
[project README](../README.md#provenance).

## How this catalog stays current

A [daily job](https://github.com/portolan-mirrors/pgc-dems/blob/main/.github/workflows/sync.yml) compares PGC's per-cell catalog ETags
with the last sync and rebuilds only the cells that changed. This collection's index last changed
on 2026-12-25 (its `updated`).

## Licence, acknowledgement and citation

CC BY 4.0 ([legal code](https://creativecommons.org/licenses/by/4.0/legalcode)). PGC's [acknowledgement policy](https://www.pgc.umn.edu/guides/user-services/acknowledgement-policy/) requires an
acknowledgement in any published work. For these DEMs:

> DEMs provided by the Byrd Polar and Climate Research Center and the Polar Geospatial Center under NSF-OPP awards 1043681, 1542736, 1543501, 1559691, 1810976, and 2129685.

For any data access through PGC:

> Geospatial support for this work provided by the Polar Geospatial Center under NSF-OPP awards 1043681, 1559691, 2129685, and 2434541.

For figures, the policy asks for: "DEM(s) created by the Polar Geospatial Center from Vantor imagery." Citation:

> Howat, Ian, et al., 2022, “The Reference Elevation Model of Antarctica – Mosaics, Version 2”, https://doi.org/10.7910/DVN/EBW8UC, Harvard Dataverse, V1, [Date Accessed].

The REMA paper:

> Howat, I. M., Porter, C., Smith, B. E., Noh, M.-J., and Morin, P., The Reference Elevation Model of Antarctica, The Cryosphere, 13, 665-674, https://doi.org/10.5194/tc-13-665-2019, 2019.

Contact for this catalog: nissim@radiant.earth.
