# REMA DEM strips, version s2s041, 2m

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s041-2m/collection.json) · [Source repository](https://github.com/portolan-mirrors/pgc-dems) · [Report a problem](https://github.com/portolan-mirrors/pgc-dems/issues) · [Hosting repository](https://source.coop/portolan-mirrors/pgc-dems)

> Agents and scripts: read [AGENTS.md](AGENTS.md) first. It has the column quirks and
> queries that were run against the published files.

An index of the 443,853 REMA strip DEM segments of version s2s041 that PGC has published as open data, one row per segment, as STAC-GeoParquet. A strip is a 2 m digital surface model extracted from one stereo pair of Vantor satellite images, so it keeps that pair's acquisition date: the strips here run from 2007-11-27 to 2025-01-01. Each row links the files in PGC's public AWS bucket (3,106,971 files, 201.7 TB); nothing is copied. The index is split into one Hive partition per acquisition year. Query it at `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s041-2m/index/year=*/items.parquet`.

## What the data is

Each row is one strip DEM segment: a 2 m digital surface model in metres above the
WGS84 ellipsoid, from one stereo pair of WorldView or GeoEye images. The guide's naming key is
`SETSM_<version>_<sensor>_<date>_<image 1>_<image 2>_<resolution>_<segment>`; ids of strips built
with SETSM's Local Surface Fitting also carry `_lsf` before the segment (`..._2m_lsf_seg1`, where
`pgc:is_lsf` is true). The segments of this collection link these files from `assets`:
<!-- An id has _lsf exactly where pgc:is_lsf is true:
SELECT id FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s041-2m/index/year=*/items.parquet', hive_partitioning = false)
WHERE regexp_matches(id, '_lsf_seg[0-9]+$') IS DISTINCT FROM "pgc:is_lsf" LIMIT 1
-->

| Asset | File | What it is (from PGC's guide) | Rows with it |
|---|---|---|---:|
| `dem` | `*_dem.tif` | 32-bit floating point elevation raster. The primary file | 443,853 |
| `mask` | `*_bitmask.tif` | 3-bit raster of data quality masks: edge, water and cloud | 443,853 |
| `matchtag` | `*_matchtag.tif` | 1 where a pixel came from a stereo match, 0 where interpolated | 443,853 |
| `hillshade` | `*_dem_10m_shade.tif` | 8-bit hillshade at 10 m | 443,853 |
| `hillshade_masked` | `*_dem_10m_shade_masked.tif` | The hillshade with the bitmask applied | 443,853 |
| `metadata` | `*_mdf.txt` | Metadata text file | 443,853 |
| `readme` | `*_readme.txt` | File contents and data disclaimer | 443,853 |

Strips are in Antarctic Polar Stereographic (EPSG:3031). From s2s040 on, the strip DEM rasters are not masked: apply the
`mask` bitmask yourself where you need the quality filter.

Release s2s041 dates from October 2022 (data mask included, not applied; improved scene merging). Release s2s042 adds mostly recent strips beside it, so query both for a full record. Strips keep their acquisition date: use them for change over time. How strips, mosaics, versions and resolutions relate is in the [catalog README](../../README.md#strips-and-mosaics).

## Quickstart

The geocells with the most strips, and the years they span:

```sql
INSTALL httpfs; LOAD httpfs;
SET s3_region = 'us-west-2';
SELECT "pgc:geocell" AS geocell, count(*) AS strips, min(year) AS first, max(year) AS last
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s041-2m/index/year=*/items.parquet', hive_partitioning = true)
GROUP BY geocell ORDER BY strips DESC LIMIT 5;
```

The best strips of 2025 by match-point density, with the URL of each DEM COG and its size:

```sql
INSTALL httpfs; LOAD httpfs;
SELECT id, datetime, "pgc:valid_area_matchtag_density" AS matchtag,
       assets.dem.href AS dem, assets.dem."file:size" AS bytes
FROM read_parquet('https://data.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s041-2m/index/year=2025/items.parquet')
WHERE "pgc:valid_area_percent" > 0.9
ORDER BY matchtag DESC LIMIT 5;
```

Open any linked COG with GDAL, rasterio or another COG reader. PGC's bucket allows anonymous
reads, range requests and cross-origin requests from any origin.

## Checksums

Of the 3,106,971 files this collection links (201.7 TB), 2,069,283 carry
an MD5 `file:checksum` (3.4 TB); the rest are multipart objects with only
`file:size`. The [project README](../README.md#checksums) explains why.

## Visuals

- **Strip density, then strips by acquisition year** (default): Below zoom 7, the overview COG: how many strips cover each 2.4 km pixel. From zoom 6, each strip footprint is coloured by the year of its stereo pair (`year`).
- **Strip density, then strips by match-point density**: Below zoom 7, the strip-density overview. From zoom 6, each strip is coloured by `matchtag`, the share of its valid pixels that SETSM matched rather than interpolated. PGC recommends filtering on this field for the highest quality strips.

## Schema

One row per PGC item, in [stac-geoparquet](https://github.com/stac-utils/stac-geoparquet) form.
Each column's description is in `table:columns` of [collection.json](collection.json) and in the
[project README](../README.md#columns). The columns of this index, and how many of its
443,853 rows give each a value:

| Column | Type | Rows with a value |
|---|---|---:|
| `assets` | `struct` | 443,853 |
| `bbox` | `struct` | 443,853 |
| `collection` | `string` | 443,853 |
| `geometry` | `geometry` | 443,853 |
| `id` | `string` | 443,853 |
| `links` | `list<struct>` | 443,853 |
| `stac_extensions` | `list<string>` | 443,853 |
| `stac_version` | `string` | 443,853 |
| `type` | `string` | 443,853 |
| `constellation` | `string` | 443,853 |
| `created` | `timestamp with time zone` | 443,853 |
| `datetime` | `timestamp with time zone` | 443,853 |
| `description` | `string` | 443,853 |
| `end_datetime` | `timestamp with time zone` | 443,853 |
| `gsd` | `double` | 443,853 |
| `instruments` | `list<string>` | 443,853 |
| `license` | `string` | 443,853 |
| `pgc:avg_convergence_angle` | `double` | 443,850 |
| `pgc:avg_expected_height_accuracy` | `double` | 443,850 |
| `pgc:avg_sun_elevs` | `list<double>` | 443,853 |
| `pgc:cloud_area_percent` | `double` | 443,853 |
| `pgc:cloud_area_sqkm` | `double` | 443,853 |
| `pgc:geocell` | `string` | 443,853 |
| `pgc:image_ids` | `list<string>` | 443,853 |
| `pgc:is_lsf` | `boolean` | 443,853 |
| `pgc:is_xtrack` | `boolean` | 443,853 |
| `pgc:masked_matchtag_density` | `double` | 443,853 |
| `pgc:pairname` | `string` | 443,853 |
| `pgc:rmse` | `double` | 443,853 |
| `pgc:s2s_version` | `string` | 443,853 |
| `pgc:setsm_version` | `string` | 443,853 |
| `pgc:stripdemid` | `string` | 443,853 |
| `pgc:valid_area_matchtag_density` | `double` | 443,853 |
| `pgc:valid_area_percent` | `double` | 443,853 |
| `pgc:valid_area_sqkm` | `double` | 443,853 |
| `pgc:water_area_percent` | `double` | 443,853 |
| `pgc:water_area_sqkm` | `double` | 443,853 |
| `proj:bbox` | `list<double>` | 442,597 |
| `proj:centroid` | `struct` | 442,597 |
| `proj:code` | `string` | 442,597 |
| `proj:epsg` | `int64` | 1,256 |
| `proj:geometry` | `geometry` | 442,597 |
| `proj:shape` | `list<int64>` | 442,597 |
| `proj:transform` | `list<double>` | 442,597 |
| `published` | `timestamp with time zone` | 443,853 |
| `start_datetime` | `timestamp with time zone` | 443,853 |
| `title` | `string` | 443,853 |
| `year` | `integer` | 443,853 (Hive partition key, with `hive_partitioning = true`) |

## Partitions

| Partition | Rows | First | Last | File |
|---|---:|---|---|---|
| year=2007 | 48 | 2007-11-27 | 2007-12-27 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s041-2m/index/year=2007/items.parquet) (0.1 MB) |
| year=2008 | 230 | 2008-01-09 | 2008-12-17 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s041-2m/index/year=2008/items.parquet) (0.3 MB) |
| year=2009 | 8,609 | 2009-01-11 | 2009-12-31 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s041-2m/index/year=2009/items.parquet) (9.6 MB) |
| year=2010 | 8,957 | 2010-01-01 | 2010-12-30 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s041-2m/index/year=2010/items.parquet) (10.2 MB) |
| year=2011 | 43,711 | 2011-01-10 | 2011-12-31 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s041-2m/index/year=2011/items.parquet) (47.9 MB) |
| year=2012 | 31,710 | 2012-01-01 | 2012-12-31 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s041-2m/index/year=2012/items.parquet) (34.7 MB) |
| year=2013 | 14,834 | 2013-01-01 | 2013-12-31 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s041-2m/index/year=2013/items.parquet) (18.1 MB) |
| year=2014 | 18,241 | 2014-01-01 | 2014-12-31 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s041-2m/index/year=2014/items.parquet) (22.4 MB) |
| year=2015 | 32,601 | 2015-01-01 | 2015-12-31 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s041-2m/index/year=2015/items.parquet) (39.2 MB) |
| year=2016 | 41,722 | 2016-01-01 | 2016-12-31 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s041-2m/index/year=2016/items.parquet) (50.6 MB) |
| year=2017 | 36,010 | 2017-01-01 | 2017-12-31 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s041-2m/index/year=2017/items.parquet) (44.1 MB) |
| year=2018 | 28,220 | 2018-01-01 | 2018-12-31 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s041-2m/index/year=2018/items.parquet) (34.9 MB) |
| year=2019 | 29,431 | 2019-01-01 | 2019-12-31 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s041-2m/index/year=2019/items.parquet) (37.6 MB) |
| year=2020 | 33,543 | 2020-01-01 | 2020-12-31 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s041-2m/index/year=2020/items.parquet) (42.7 MB) |
| year=2021 | 26,412 | 2021-01-01 | 2021-12-31 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s041-2m/index/year=2021/items.parquet) (33.7 MB) |
| year=2022 | 29,261 | 2022-01-01 | 2022-12-31 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s041-2m/index/year=2022/items.parquet) (37.3 MB) |
| year=2023 | 30,438 | 2023-01-01 | 2023-12-31 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s041-2m/index/year=2023/items.parquet) (37.5 MB) |
| year=2024 | 29,845 | 2024-01-01 | 2024-12-31 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s041-2m/index/year=2024/items.parquet) (37.5 MB) |
| year=2025 | 30 | 2025-01-01 | 2025-01-01 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s041-2m/index/year=2025/items.parquet) (0.1 MB) |

## Known limitations

The limits every strip collection shares, and its suitable and unsuitable uses, are in
the [project README](../README.md#uses-and-limits). Specific to this collection:

- In 1,256 of the 443,853 rows, PGC's item gives `proj:code`, `proj:shape`, `proj:transform` and `proj:bbox` as null. All of them give the CRS in the older `proj:epsg` field instead. Read the grid from the COG itself there.
<!-- 1,256 rows have all four null:
SELECT count(*) FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s041-2m/index/year=*/items.parquet', hive_partitioning = false) HAVING count(*) FILTER (WHERE "proj:code" IS NULL AND "proj:shape" IS NULL AND "proj:transform" IS NULL AND "proj:bbox" IS NULL) <> 1256
-->
<!-- 1,256 of them have a proj:epsg:
SELECT count(*) FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s041-2m/index/year=*/items.parquet', hive_partitioning = false) HAVING count(*) FILTER (WHERE "proj:code" IS NULL AND "proj:shape" IS NULL AND "proj:transform" IS NULL AND "proj:bbox" IS NULL AND "proj:epsg" IS NOT NULL) <> 1256
-->

## Provenance

Built from every item JSON under PGC's [static STAC catalog](https://pgc-opendata-dems.s3.us-west-2.amazonaws.com/rema/strips/s2s041/2m.json) for this
collection (443,853 items; the newest `published` date is 2025-04-14).
8,792 asset hrefs PGC wrote relative to the item JSON were made absolute.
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

> Howat, Ian, et al., 2022, “The Reference Elevation Model of Antarctica – Strips, Version 4.1”, https://doi.org/10.7910/DVN/X7NDNY, Harvard Dataverse, V1, [Date Accessed].

The REMA paper:

> Howat, I. M., Porter, C., Smith, B. E., Noh, M.-J., and Morin, P., The Reference Elevation Model of Antarctica, The Cryosphere, 13, 665-674, https://doi.org/10.5194/tc-13-665-2019, 2019.

Contact for this catalog: nissim@radiant.earth.
