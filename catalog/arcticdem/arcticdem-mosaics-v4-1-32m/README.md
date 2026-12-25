# ArcticDEM DEM mosaic v4.1, 32m

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v4-1-32m/collection.json) · [Source repository](https://github.com/portolan-mirrors/pgc-dems) · [Report a problem](https://github.com/portolan-mirrors/pgc-dems/issues) · [Hosting repository](https://source.coop/portolan-mirrors/pgc-dems)

> Agents and scripts: read [AGENTS.md](AGENTS.md) first. It has the column quirks and
> queries that were run against the published files.

An index of the 2,485 tiles of the ArcticDEM DEM mosaic v4.1 at 32m, one row per tile, as STAC-GeoParquet. A mosaic tile combines many strip DEMs of different dates into one surface (median-style method). Each row links the files in PGC's public AWS bucket (19,880 files, 128 GB); nothing is copied. The index is split into one file. Query it at `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v4-1-32m/index/tiles.parquet`.

## What the data is

Each row is one mosaic tile in NSIDC Sea Ice Polar Stereographic North (EPSG:3413): the DEM in metres above the WGS84
ellipsoid, plus the auxiliary rasters PGC provides for the version. The naming key is
`<supertile>_<resolution>_<version>`. The tiles of this collection link these files from
`assets` (descriptions from PGC's guide): `dem` (32-bit elevation; 2,485 rows), `hillshade` (10 m hillshade; 2,485 rows), `mad` (median absolute deviation of the contributing DEMs; 2,485 rows), `count` (number of contributing DEMs; 2,485 rows), `mindate` (earliest contributing date, in days since 2000-01-01; 2,485 rows), `maxdate` (latest contributing date, in days since 2000-01-01; 2,485 rows), `datamask` (1 where heights come purely from SETSM; 2,485 rows), `metadata` (`*_meta.txt` text file; 2,485 rows). Tiles are
100 by 100 km.

Mosaic v4.1 was released in July 2023 (median-style method). The 32m tiles are a reduced-resolution version of the 2 m surface, for regional work. How strips, mosaics, versions and resolutions relate is in the [catalog README](../../README.md#strips-and-mosaics).

## Quickstart

The whole domain at 32 m: how many tiles and DEM bytes a full download takes:

```sql
INSTALL httpfs; LOAD httpfs;
SET s3_region = 'us-west-2';
SELECT count(*) AS tiles, round(sum(assets.dem."file:size") / 1e9, 2) AS dem_gb,
       min(start_datetime) AS first_strip, max(end_datetime) AS last_strip
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v4-1-32m/index/tiles.parquet');
```

The tiles built from the most strip DEMs, where the `count` and `mad` rasters say the most:

```sql
INSTALL httpfs; LOAD httpfs;
SET s3_region = 'us-west-2';
SELECT id, "pgc:num_components" AS dems, assets.count.href AS count_cog, assets.mad.href AS mad_cog
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v4-1-32m/index/tiles.parquet')
ORDER BY dems DESC LIMIT 5;
```

The tiles that cover a point, with the URL of each DEM COG:

```sql
INSTALL httpfs; LOAD httpfs; INSTALL spatial; LOAD spatial;
SET s3_region = 'us-west-2';
SELECT id, "pgc:num_components" AS dems, assets.dem.href AS dem
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v4-1-32m/index/tiles.parquet')
WHERE ST_Intersects(geometry, ST_Point(-38.46, 72.58));
```

Open any linked COG with GDAL, rasterio or another COG reader. PGC's bucket allows anonymous
reads, range requests and cross-origin requests from any origin.

## Checksums

Of the 19,880 files this collection links (128 GB), 14,162 carry
an MD5 `file:checksum` (11 GB); the rest are multipart objects with only
`file:size`. The [project README](../README.md#checksums) explains why.

## Visuals

- **Shaded relief tinted by elevation** (default): The mosaic's overview COG: multidirectional hillshade of the mosaic, tinted by height above the WGS84 ellipsoid from dark blue at sea level through grey to yellow at the highest ground (a cividis-like ramp). Needs maplibre-cog-protocol for cog:// sources.

## Schema

One row per PGC item, in [stac-geoparquet](https://github.com/stac-utils/stac-geoparquet) form.
Each column's description is in `table:columns` of [collection.json](collection.json) and in the
[project README](../README.md#columns). The columns of this index, and how many of its
2,485 rows give each a value:

| Column | Type | Rows with a value |
|---|---|---:|
| `assets` | `struct` | 2,485 |
| `bbox` | `struct` | 2,485 |
| `collection` | `string` | 2,485 |
| `geometry` | `geometry` | 2,485 |
| `id` | `string` | 2,485 |
| `links` | `list<struct>` | 2,485 |
| `stac_extensions` | `list<string>` | 2,485 |
| `stac_version` | `string` | 2,485 |
| `type` | `string` | 2,485 |
| `constellation` | `string` | 2,485 |
| `created` | `timestamp with time zone` | 2,485 |
| `datetime` | `timestamp with time zone` | 2,485 |
| `description` | `string` | 2,485 |
| `end_datetime` | `timestamp with time zone` | 2,485 |
| `gsd` | `int64` | 2,485 |
| `license` | `string` | 2,485 |
| `pgc:data_perc` | `double` | 2,485 |
| `pgc:num_components` | `int64` | 2,485 |
| `pgc:pairname_ids` | `list<string>` | 2,485 |
| `pgc:release_version` | `string` | 2,485 |
| `pgc:supertile` | `string` | 2,485 |
| `pgc:tile` | `string` | 2,485 |
| `proj:bbox` | `list<int64>` | 2,485 |
| `proj:centroid` | `struct` | 2,485 |
| `proj:code` | `string` | 2,485 |
| `proj:geometry` | `geometry` | 2,485 |
| `proj:shape` | `list<int64>` | 2,485 |
| `proj:transform` | `list<double>` | 2,485 |
| `published` | `timestamp with time zone` | 2,485 |
| `start_datetime` | `timestamp with time zone` | 2,485 |
| `title` | `string` | 2,485 |

## Partitions

| Partition | Rows | First | Last | File |
|---|---:|---|---|---|
| all tiles | 2,485 | 2007-11-05 | 2021-11-09 | [tiles.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v4-1-32m/index/tiles.parquet) (5.1 MB) |

## Known limitations

The limits every mosaic collection shares, and its suitable and unsuitable uses, are in
the [project README](../README.md#uses-and-limits). Specific to this collection:

- Alaska strips acquired from June 2022 on are not public, because of the licence of the source imagery (EOCL).

## Provenance

Built from every item JSON under PGC's [static STAC catalog](https://pgc-opendata-dems.s3.us-west-2.amazonaws.com/arcticdem/mosaics/v4.1/32m.json) for this
collection (2,485 items; the newest `published` date is 2023-07-19).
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

> Porter, C., Howat, I., Noh, M.J., Husby, E., Khuvis, S., Danish, E., Tomko, K., Gardiner, J., Negrete, A., Yadav, B., Klassen, J., Kelleher, C., Cloutier, M., Bakker, J., Enos, J., Arnold, G., Bauer, G., and Morin, P., 2023, “ArcticDEM – Mosaics, Version 4.1”, https://doi.org/10.7910/DVN/3VDC4W, Harvard Dataverse, V1, [Date Accessed].

Contact for this catalog: nissim@radiant.earth.
