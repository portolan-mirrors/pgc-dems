# REMA DEM mosaic v2.0, 32m

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/pgc-dems/rema/rema-mosaics-v2-0-32m/collection.json) · [Source repository](https://github.com/portolan-mirrors/pgc-dems) · [Report a problem](https://github.com/portolan-mirrors/pgc-dems/issues) · [Hosting repository](https://source.coop/portolan-mirrors/pgc-dems)

> Agents and scripts: read [AGENTS.md](AGENTS.md) first. It has the column quirks and
> queries that were run against the published files.

An index of the 1,523 tiles of the REMA DEM mosaic v2.0 at 32m, one row per tile, as STAC-GeoParquet. A mosaic tile combines many strip DEMs of different dates into one surface (median-style method). Each row links the files in PGC's public AWS bucket (10,661 files, 120 GB); nothing is copied. The index is split into one file. Query it at `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/rema/rema-mosaics-v2-0-32m/index/tiles.parquet`.

## What the data is

Each row is one mosaic tile in Antarctic Polar Stereographic (EPSG:3031): the DEM in metres above the WGS84
ellipsoid, plus the auxiliary rasters PGC provides for the version. The naming key is
`<supertile>_<resolution>_<version>`. The tiles of this collection link these files from
`assets` (descriptions from PGC's guide): `dem` (32-bit elevation; 1,523 rows), `hillshade` (10 m hillshade; 1,523 rows), `mad` (median absolute deviation of the contributing DEMs; 1,523 rows), `count` (number of contributing DEMs; 1,523 rows), `mindate` (earliest contributing date, in days since 2000-01-01; 1,523 rows), `maxdate` (latest contributing date, in days since 2000-01-01; 1,523 rows), `metadata` (`*_meta.txt` text file; 1,523 rows). Tiles are
100 by 100 km.

Mosaic v2.0 was released in October 2022 (median-style method). The 32m tiles are a reduced-resolution version of the 2 m surface, for regional work. How strips, mosaics, versions and resolutions relate is in the [catalog README](../../README.md#strips-and-mosaics).

## Quickstart

The whole domain at 32 m: how many tiles and DEM bytes a full download takes:

```sql
INSTALL httpfs; LOAD httpfs;
SET s3_region = 'us-west-2';
SELECT count(*) AS tiles, round(sum(assets.dem."file:size") / 1e9, 2) AS dem_gb,
       min(start_datetime) AS first_strip, max(end_datetime) AS last_strip
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/rema/rema-mosaics-v2-0-32m/index/tiles.parquet');
```

The tiles built from the most strip DEMs, where the `count` and `mad` rasters say the most:

```sql
INSTALL httpfs; LOAD httpfs;
SET s3_region = 'us-west-2';
SELECT id, "pgc:num_components" AS dems, assets.count.href AS count_cog, assets.mad.href AS mad_cog
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/rema/rema-mosaics-v2-0-32m/index/tiles.parquet')
ORDER BY dems DESC LIMIT 5;
```

The tiles that cover a point, with the URL of each DEM COG:

```sql
INSTALL httpfs; LOAD httpfs; INSTALL spatial; LOAD spatial;
SET s3_region = 'us-west-2';
SELECT id, "pgc:num_components" AS dems, assets.dem.href AS dem
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/rema/rema-mosaics-v2-0-32m/index/tiles.parquet')
WHERE ST_Intersects(geometry, ST_Point(-85.62, -78.52));
```

Open any linked COG with GDAL, rasterio or another COG reader. PGC's bucket allows anonymous
reads, range requests and cross-origin requests from any origin.

## Checksums

Of the 10,661 files this collection links (120 GB), 7,780 carry
an MD5 `file:checksum` (8 GB); the rest are multipart objects with only
`file:size`. The [project README](../README.md#checksums) explains why.

## Visuals

- **Shaded relief tinted by elevation** (default): The mosaic's overview COG: multidirectional hillshade of the mosaic, tinted by height above the WGS84 ellipsoid from dark blue at sea level through grey to yellow at the highest ground (a cividis-like ramp). Needs maplibre-cog-protocol for cog:// sources.

## Schema

One row per PGC item, in [stac-geoparquet](https://github.com/stac-utils/stac-geoparquet) form.
Each column's description is in `table:columns` of [collection.json](collection.json) and in the
[project README](../README.md#columns). The columns of this index, and how many of its
1,523 rows give each a value:

| Column | Type | Rows with a value |
|---|---|---:|
| `assets` | `struct` | 1,523 |
| `bbox` | `struct` | 1,523 |
| `collection` | `string` | 1,523 |
| `geometry` | `geometry` | 1,523 |
| `id` | `string` | 1,523 |
| `links` | `list<struct>` | 1,523 |
| `stac_extensions` | `list<string>` | 1,523 |
| `stac_version` | `string` | 1,523 |
| `type` | `string` | 1,523 |
| `constellation` | `string` | 1,523 |
| `created` | `timestamp with time zone` | 1,523 |
| `datetime` | `timestamp with time zone` | 1,523 |
| `description` | `string` | 1,523 |
| `end_datetime` | `timestamp with time zone` | 1,523 |
| `gsd` | `int64` | 1,523 |
| `license` | `string` | 1,523 |
| `pgc:data_perc` | `double` | 1,523 |
| `pgc:num_components` | `int64` | 1,523 |
| `pgc:pairname_ids` | `list<string>` | 1,523 |
| `pgc:release_version` | `string` | 1,523 |
| `pgc:supertile` | `string` | 1,523 |
| `pgc:tile` | `string` | 1,523 |
| `proj:bbox` | `list<double>` | 1,523 |
| `proj:centroid` | `struct` | 1,523 |
| `proj:code` | `string` | 1,523 |
| `proj:geometry` | `geometry` | 1,523 |
| `proj:shape` | `list<int64>` | 1,523 |
| `proj:transform` | `list<double>` | 1,523 |
| `published` | `timestamp with time zone` | 1,523 |
| `start_datetime` | `timestamp with time zone` | 1,523 |
| `title` | `string` | 1,523 |

## Partitions

| Partition | Rows | First | Last | File |
|---|---:|---|---|---|
| all tiles | 1,523 | 2007-11-27 | 2021-10-26 | [tiles.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/rema/rema-mosaics-v2-0-32m/index/tiles.parquet) (3.3 MB) |

## Known limitations

The limits every mosaic collection shares, and its suitable and unsuitable uses, are in
the [project README](../README.md#uses-and-limits). Specific to this collection:

- None measured: every asset href in the 1,523 rows is an object in PGC's bucket, and every row has its projection fields.

## Provenance

Built from every item JSON under PGC's [static STAC catalog](https://pgc-opendata-dems.s3.us-west-2.amazonaws.com/rema/mosaics/v2.0/32m.json) for this
collection (1,523 items; the newest `published` date is 2022-10-19).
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
