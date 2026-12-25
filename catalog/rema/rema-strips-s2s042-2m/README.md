# REMA DEM strips, version s2s042, 2m

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s042-2m/collection.json) · [Source repository](https://github.com/portolan-mirrors/pgc-dems) · [Report a problem](https://github.com/portolan-mirrors/pgc-dems/issues) · [Hosting repository](https://source.coop/portolan-mirrors/pgc-dems)

> Agents and scripts: read [AGENTS.md](AGENTS.md) first. It has the column quirks and
> queries that were run against the published files.

An index of the 23,449 REMA strip DEM segments of version s2s042 that PGC has published as open data, one row per segment, as STAC-GeoParquet. A strip is a 2 m digital surface model extracted from one stereo pair of Vantor satellite images, so it keeps that pair's acquisition date: the strips here run from 2007-12-25 to 2026-01-01. Each row links the files in PGC's public AWS bucket (164,143 files, 13.6 TB); nothing is copied. The index is split into one Hive partition per acquisition year. Query it at `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s042-2m/index/year=*/items.parquet`.

## What the data is

Each row is one strip DEM segment: a 2 m digital surface model in metres above the
WGS84 ellipsoid, from one stereo pair of WorldView or GeoEye images. The guide's naming key is
`SETSM_<version>_<sensor>_<date>_<image 1>_<image 2>_<resolution>_<segment>`; ids of strips built
with SETSM's Local Surface Fitting also carry `_lsf` before the segment (`..._2m_lsf_seg1`, where
`pgc:is_lsf` is true). The segments of this collection link these files from `assets`:
<!-- An id has _lsf exactly where pgc:is_lsf is true:
SELECT id FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s042-2m/index/year=*/items.parquet', hive_partitioning = false)
WHERE regexp_matches(id, '_lsf_seg[0-9]+$') IS DISTINCT FROM "pgc:is_lsf" LIMIT 1
-->

| Asset | File | What it is (from PGC's guide) | Rows with it |
|---|---|---|---:|
| `dem` | `*_dem.tif` | 32-bit floating point elevation raster. The primary file | 23,449 |
| `mask` | `*_bitmask.tif` | 3-bit raster of data quality masks: edge, water and cloud | 23,449 |
| `matchtag` | `*_matchtag.tif` | 1 where a pixel came from a stereo match, 0 where interpolated | 23,449 |
| `hillshade` | `*_dem_10m_shade.tif` | 8-bit hillshade at 10 m | 23,449 |
| `hillshade_masked` | `*_dem_10m_shade_masked.tif` | The hillshade with the bitmask applied | 23,449 |
| `metadata` | `*_mdf.txt` | Metadata text file | 23,449 |
| `readme` | `*_readme.txt` | File contents and data disclaimer | 23,449 |

Strips are in Antarctic Polar Stereographic (EPSG:3031). From s2s040 on, the strip DEM rasters are not masked: apply the
`mask` bitmask yourself where you need the quality filter.

Release s2s042 is not in PGC's products guide yet; every item's `published` date is 2026-12-24. It adds mostly recent strips beside s2s041 rather than replacing it, so query both for a full record. Strips keep their acquisition date: use them for change over time. How strips, mosaics, versions and resolutions relate is in the [catalog README](../../README.md#strips-and-mosaics).

## Quickstart

How this release adds to s2s041, year by year (a join across the two strip collections):

```sql
INSTALL httpfs; LOAD httpfs;
SET s3_region = 'us-west-2';
WITH new AS (SELECT year, count(*) AS s2s042 FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s042-2m/index/year=*/items.parquet', hive_partitioning = true) GROUP BY year),
     old AS (SELECT year, count(*) AS s2s041 FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s041-2m/index/year=*/items.parquet', hive_partitioning = true) GROUP BY year)
SELECT year, coalesce(s2s041, 0) AS s2s041, s2s042
FROM new LEFT JOIN old USING (year) ORDER BY year DESC LIMIT 5;
```

The best strips of 2026 by match-point density, with the URL of each DEM COG and its size:

```sql
INSTALL httpfs; LOAD httpfs;
SELECT id, datetime, "pgc:valid_area_matchtag_density" AS matchtag,
       assets.dem.href AS dem, assets.dem."file:size" AS bytes
FROM read_parquet('https://data.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s042-2m/index/year=2026/items.parquet')
WHERE "pgc:valid_area_percent" > 0.9
ORDER BY matchtag DESC LIMIT 5;
```

Open any linked COG with GDAL, rasterio or another COG reader. PGC's bucket allows anonymous
reads, range requests and cross-origin requests from any origin.

## Checksums

Of the 164,143 files this collection links (13.6 TB), 107,237 carry
an MD5 `file:checksum` (163 GB); the rest are multipart objects with only
`file:size`. The [project README](../README.md#checksums) explains why.

## Visuals

- **Strip density, then strips by acquisition year** (default): Below zoom 7, the overview COG: how many strips cover each 2.4 km pixel. From zoom 6, each strip footprint is coloured by the year of its stereo pair (`year`).
- **Strip density, then strips by match-point density**: Below zoom 7, the strip-density overview. From zoom 6, each strip is coloured by `matchtag`, the share of its valid pixels that SETSM matched rather than interpolated. PGC recommends filtering on this field for the highest quality strips.

## Schema

One row per PGC item, in [stac-geoparquet](https://github.com/stac-utils/stac-geoparquet) form.
Each column's description is in `table:columns` of [collection.json](collection.json) and in the
[project README](../README.md#columns). The columns of this index, and how many of its
23,449 rows give each a value:

| Column | Type | Rows with a value |
|---|---|---:|
| `assets` | `struct` | 23,449 |
| `bbox` | `struct` | 23,449 |
| `collection` | `string` | 23,449 |
| `geometry` | `geometry` | 23,449 |
| `id` | `string` | 23,449 |
| `links` | `list<struct>` | 23,449 |
| `stac_extensions` | `list<string>` | 23,449 |
| `stac_version` | `string` | 23,449 |
| `type` | `string` | 23,449 |
| `constellation` | `string` | 23,449 |
| `created` | `timestamp with time zone` | 23,449 |
| `datetime` | `timestamp with time zone` | 23,449 |
| `description` | `string` | 23,449 |
| `end_datetime` | `timestamp with time zone` | 23,449 |
| `gsd` | `"null"` | 0 |
| `instruments` | `list<string>` | 23,449 |
| `license` | `string` | 23,449 |
| `pgc:avg_convergence_angle` | `double` | 23,449 |
| `pgc:avg_expected_height_accuracy` | `double` | 23,449 |
| `pgc:avg_sun_elevs` | `list<double>` | 23,449 |
| `pgc:cloud_area_percent` | `double` | 23,449 |
| `pgc:cloud_area_sqkm` | `double` | 23,449 |
| `pgc:geocell` | `string` | 23,449 |
| `pgc:image_ids` | `list<string>` | 23,449 |
| `pgc:is_lsf` | `boolean` | 23,449 |
| `pgc:is_xtrack` | `boolean` | 23,449 |
| `pgc:masked_matchtag_density` | `double` | 23,449 |
| `pgc:pairname` | `string` | 23,449 |
| `pgc:rmse` | `double` | 23,449 |
| `pgc:s2s_version` | `string` | 23,449 |
| `pgc:setsm_version` | `string` | 23,449 |
| `pgc:stripdemid` | `string` | 23,449 |
| `pgc:valid_area_matchtag_density` | `double` | 23,449 |
| `pgc:valid_area_percent` | `double` | 23,449 |
| `pgc:valid_area_sqkm` | `double` | 23,449 |
| `pgc:water_area_percent` | `double` | 23,449 |
| `pgc:water_area_sqkm` | `double` | 23,449 |
| `proj:bbox` | `"null"` | 0 |
| `proj:centroid` | `struct` | 23,449 |
| `proj:code` | `"null"` | 0 |
| `proj:shape` | `"null"` | 0 |
| `proj:transform` | `"null"` | 0 |
| `published` | `timestamp with time zone` | 23,449 |
| `start_datetime` | `timestamp with time zone` | 23,449 |
| `title` | `string` | 23,449 |
| `year` | `integer` | 23,449 (Hive partition key, with `hive_partitioning = true`) |

## Partitions

| Partition | Rows | First | Last | File |
|---|---:|---|---|---|
| year=2007 | 1 | 2007-12-25 | 2007-12-25 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s042-2m/index/year=2007/items.parquet) (0.1 MB) |
| year=2008 | 7 | 2008-01-17 | 2008-11-30 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s042-2m/index/year=2008/items.parquet) (0.1 MB) |
| year=2009 | 22 | 2009-01-25 | 2009-12-28 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s042-2m/index/year=2009/items.parquet) (0.1 MB) |
| year=2010 | 71 | 2010-01-16 | 2010-12-27 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s042-2m/index/year=2010/items.parquet) (0.1 MB) |
| year=2011 | 1,096 | 2011-01-11 | 2011-12-31 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s042-2m/index/year=2011/items.parquet) (1.1 MB) |
| year=2012 | 343 | 2012-01-01 | 2012-12-31 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s042-2m/index/year=2012/items.parquet) (0.4 MB) |
| year=2013 | 72 | 2013-01-01 | 2013-12-26 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s042-2m/index/year=2013/items.parquet) (0.1 MB) |
| year=2014 | 46 | 2014-01-09 | 2014-12-25 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s042-2m/index/year=2014/items.parquet) (0.1 MB) |
| year=2015 | 44 | 2015-01-03 | 2015-12-31 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s042-2m/index/year=2015/items.parquet) (0.1 MB) |
| year=2016 | 81 | 2016-01-04 | 2016-12-31 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s042-2m/index/year=2016/items.parquet) (0.2 MB) |
| year=2017 | 84 | 2017-01-07 | 2017-12-31 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s042-2m/index/year=2017/items.parquet) (0.2 MB) |
| year=2018 | 122 | 2018-01-02 | 2018-12-30 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s042-2m/index/year=2018/items.parquet) (0.2 MB) |
| year=2019 | 151 | 2019-01-07 | 2019-12-30 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s042-2m/index/year=2019/items.parquet) (0.2 MB) |
| year=2020 | 910 | 2020-01-07 | 2020-12-30 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s042-2m/index/year=2020/items.parquet) (1.0 MB) |
| year=2021 | 523 | 2021-01-05 | 2021-12-30 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s042-2m/index/year=2021/items.parquet) (0.6 MB) |
| year=2022 | 28 | 2022-01-05 | 2022-11-16 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s042-2m/index/year=2022/items.parquet) (0.1 MB) |
| year=2023 | 291 | 2023-01-18 | 2023-12-30 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s042-2m/index/year=2023/items.parquet) (0.4 MB) |
| year=2024 | 1,038 | 2024-01-11 | 2024-12-31 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s042-2m/index/year=2024/items.parquet) (1.1 MB) |
| year=2025 | 18,509 | 2025-01-01 | 2025-12-31 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s042-2m/index/year=2025/items.parquet) (19.1 MB) |
| year=2026 | 10 | 2026-01-01 | 2026-01-01 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s042-2m/index/year=2026/items.parquet) (0.1 MB) |

## Known limitations

The limits every strip collection shares, and its suitable and unsuitable uses, are in
the [project README](../README.md#uses-and-limits). Specific to this collection:

- In every row, PGC's item gives `proj:code`, `proj:shape`, `proj:transform` and `proj:bbox` as null. Read the grid from the COG itself there.
<!-- 23,449 rows have all four null:
SELECT count(*) FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s042-2m/index/year=*/items.parquet', hive_partitioning = false) HAVING count(*) FILTER (WHERE "proj:code" IS NULL AND "proj:shape" IS NULL AND "proj:transform" IS NULL AND "proj:bbox" IS NULL) <> 23449
-->

## Provenance

Built from every item JSON under PGC's [static STAC catalog](https://pgc-opendata-dems.s3.us-west-2.amazonaws.com/rema/strips/s2s042/2m.json) for this
collection (23,449 items; the newest `published` date is 2026-12-24).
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

PGC's products guide gives no citation for s2s042. Its citation for release s2s041 is below; name s2s042 where you use it:

> Howat, Ian, et al., 2022, “The Reference Elevation Model of Antarctica – Strips, Version 4.1”, https://doi.org/10.7910/DVN/X7NDNY, Harvard Dataverse, V1, [Date Accessed].

The REMA paper:

> Howat, I. M., Porter, C., Smith, B. E., Noh, M.-J., and Morin, P., The Reference Elevation Model of Antarctica, The Cryosphere, 13, 665-674, https://doi.org/10.5194/tc-13-665-2019, 2019.

Contact for this catalog: nissim@radiant.earth.
