# ArcticDEM DEM strips, version s2s042, 2m

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s042-2m/collection.json) · [Source repository](https://github.com/portolan-mirrors/pgc-dems) · [Report a problem](https://github.com/portolan-mirrors/pgc-dems/issues) · [Hosting repository](https://source.coop/portolan-mirrors/pgc-dems)

> Agents and scripts: read [AGENTS.md](AGENTS.md) first. It has the column quirks and
> queries that were run against the published files.

An index of the 26,350 ArcticDEM strip DEM segments of version s2s042 that PGC has published as open data, one row per segment, as STAC-GeoParquet. A strip is a 2 m digital surface model extracted from one stereo pair of Vantor satellite images, so it keeps that pair's acquisition date: the strips here run from 2008-07-19 to 2025-11-24. Each row links the files in PGC's public AWS bucket (184,450 files, 14.2 TB); nothing is copied. The index is split into one Hive partition per acquisition year. Query it at `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s042-2m/index/year=*/items.parquet`.

## What the data is

Each row is one strip DEM segment: a 2 m digital surface model in metres above the
WGS84 ellipsoid, from one stereo pair of WorldView or GeoEye images. The guide's naming key is
`SETSM_<version>_<sensor>_<date>_<image 1>_<image 2>_<resolution>_<segment>`; ids of strips built
with SETSM's Local Surface Fitting also carry `_lsf` before the segment (`..._2m_lsf_seg1`, where
`pgc:is_lsf` is true). The segments of this collection link these files from `assets`:
<!-- An id has _lsf exactly where pgc:is_lsf is true:
SELECT id FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s042-2m/index/year=*/items.parquet', hive_partitioning = false)
WHERE regexp_matches(id, '_lsf_seg[0-9]+$') IS DISTINCT FROM "pgc:is_lsf" LIMIT 1
-->

| Asset | File | What it is (from PGC's guide) | Rows with it |
|---|---|---|---:|
| `dem` | `*_dem.tif` | 32-bit floating point elevation raster. The primary file | 26,350 |
| `mask` | `*_bitmask.tif` | 3-bit raster of data quality masks: edge, water and cloud | 26,350 |
| `matchtag` | `*_matchtag.tif` | 1 where a pixel came from a stereo match, 0 where interpolated | 26,350 |
| `hillshade` | `*_dem_10m_shade.tif` | 8-bit hillshade at 10 m | 26,350 |
| `hillshade_masked` | `*_dem_10m_shade_masked.tif` | The hillshade with the bitmask applied | 26,350 |
| `metadata` | `*_mdf.txt` | Metadata text file | 26,350 |
| `readme` | `*_readme.txt` | File contents and data disclaimer | 26,350 |

Strips are in NSIDC Sea Ice Polar Stereographic North (EPSG:3413). From s2s040 on, the strip DEM rasters are not masked: apply the
`mask` bitmask yourself where you need the quality filter.

Release s2s042 is not in PGC's products guide yet; every item's `published` date is 2026-12-24. It adds mostly recent strips beside s2s041 rather than replacing it, so query both for a full record. Strips keep their acquisition date: use them for change over time. How strips, mosaics, versions and resolutions relate is in the [catalog README](../../README.md#strips-and-mosaics).

## Quickstart

How this release adds to s2s041, year by year (a join across the two strip collections):

```sql
INSTALL httpfs; LOAD httpfs;
SET s3_region = 'us-west-2';
WITH new AS (SELECT year, count(*) AS s2s042 FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s042-2m/index/year=*/items.parquet', hive_partitioning = true) GROUP BY year),
     old AS (SELECT year, count(*) AS s2s041 FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s041-2m/index/year=*/items.parquet', hive_partitioning = true) GROUP BY year)
SELECT year, coalesce(s2s041, 0) AS s2s041, s2s042
FROM new LEFT JOIN old USING (year) ORDER BY year DESC LIMIT 5;
```

The best strips of 2025 by match-point density, with the URL of each DEM COG and its size:

```sql
INSTALL httpfs; LOAD httpfs;
SELECT id, datetime, "pgc:valid_area_matchtag_density" AS matchtag,
       assets.dem.href AS dem, assets.dem."file:size" AS bytes
FROM read_parquet('https://data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s042-2m/index/year=2025/items.parquet')
WHERE "pgc:valid_area_percent" > 0.9
ORDER BY matchtag DESC LIMIT 5;
```

Open any linked COG with GDAL, rasterio or another COG reader. PGC's bucket allows anonymous
reads, range requests and cross-origin requests from any origin.

## Checksums

Of the 184,450 files this collection links (14.2 TB), 129,651 carry
an MD5 `file:checksum` (193 GB); the rest are multipart objects with only
`file:size`. The [project README](../README.md#checksums) explains why.

## Visuals

- **Strip density, then strips by acquisition year** (default): Below zoom 7, the overview COG: how many strips cover each 2.4 km pixel. From zoom 6, each strip footprint is coloured by the year of its stereo pair (`year`).
- **Strip density, then strips by match-point density**: Below zoom 7, the strip-density overview. From zoom 6, each strip is coloured by `matchtag`, the share of its valid pixels that SETSM matched rather than interpolated. PGC recommends filtering on this field for the highest quality strips.

## Schema

One row per PGC item, in [stac-geoparquet](https://github.com/stac-utils/stac-geoparquet) form.
Each column's description is in `table:columns` of [collection.json](collection.json) and in the
[project README](../README.md#columns). The columns of this index, and how many of its
26,350 rows give each a value:

| Column | Type | Rows with a value |
|---|---|---:|
| `assets` | `struct` | 26,350 |
| `bbox` | `struct` | 26,350 |
| `collection` | `string` | 26,350 |
| `geometry` | `geometry` | 26,350 |
| `id` | `string` | 26,350 |
| `links` | `list<struct>` | 26,350 |
| `stac_extensions` | `list<string>` | 26,350 |
| `stac_version` | `string` | 26,350 |
| `type` | `string` | 26,350 |
| `constellation` | `string` | 26,350 |
| `created` | `timestamp with time zone` | 26,350 |
| `datetime` | `timestamp with time zone` | 26,350 |
| `description` | `string` | 26,350 |
| `end_datetime` | `timestamp with time zone` | 26,350 |
| `gsd` | `"null"` | 0 |
| `instruments` | `list<string>` | 26,350 |
| `license` | `string` | 26,350 |
| `pgc:avg_convergence_angle` | `double` | 26,350 |
| `pgc:avg_expected_height_accuracy` | `double` | 26,350 |
| `pgc:avg_sun_elevs` | `list<double>` | 26,350 |
| `pgc:cloud_area_percent` | `double` | 26,350 |
| `pgc:cloud_area_sqkm` | `double` | 26,350 |
| `pgc:geocell` | `string` | 26,350 |
| `pgc:image_ids` | `list<string>` | 26,350 |
| `pgc:is_lsf` | `boolean` | 26,350 |
| `pgc:is_xtrack` | `boolean` | 26,350 |
| `pgc:masked_matchtag_density` | `double` | 26,350 |
| `pgc:pairname` | `string` | 26,350 |
| `pgc:rmse` | `double` | 26,350 |
| `pgc:s2s_version` | `string` | 26,350 |
| `pgc:setsm_version` | `string` | 26,350 |
| `pgc:stripdemid` | `string` | 26,350 |
| `pgc:valid_area_matchtag_density` | `double` | 26,350 |
| `pgc:valid_area_percent` | `double` | 26,350 |
| `pgc:valid_area_sqkm` | `double` | 26,350 |
| `pgc:water_area_percent` | `double` | 26,350 |
| `pgc:water_area_sqkm` | `double` | 26,350 |
| `proj:bbox` | `"null"` | 0 |
| `proj:centroid` | `struct` | 26,350 |
| `proj:code` | `"null"` | 0 |
| `proj:shape` | `"null"` | 0 |
| `proj:transform` | `"null"` | 0 |
| `published` | `timestamp with time zone` | 26,350 |
| `start_datetime` | `timestamp with time zone` | 26,350 |
| `title` | `string` | 26,350 |
| `year` | `integer` | 26,350 (Hive partition key, with `hive_partitioning = true`) |

## Partitions

| Partition | Rows | First | Last | File |
|---|---:|---|---|---|
| year=2008 | 1 | 2008-07-19 | 2008-07-19 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s042-2m/index/year=2008/items.parquet) (0.1 MB) |
| year=2009 | 5 | 2009-04-16 | 2009-09-13 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s042-2m/index/year=2009/items.parquet) (0.1 MB) |
| year=2010 | 330 | 2010-02-15 | 2010-09-24 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s042-2m/index/year=2010/items.parquet) (0.4 MB) |
| year=2011 | 139 | 2011-02-21 | 2011-09-18 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s042-2m/index/year=2011/items.parquet) (0.2 MB) |
| year=2012 | 53 | 2012-02-27 | 2012-10-18 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s042-2m/index/year=2012/items.parquet) (0.1 MB) |
| year=2013 | 84 | 2013-02-08 | 2013-12-21 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s042-2m/index/year=2013/items.parquet) (0.2 MB) |
| year=2014 | 105 | 2014-02-20 | 2014-11-03 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s042-2m/index/year=2014/items.parquet) (0.2 MB) |
| year=2015 | 111 | 2015-02-20 | 2015-12-25 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s042-2m/index/year=2015/items.parquet) (0.2 MB) |
| year=2016 | 84 | 2016-02-08 | 2016-12-29 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s042-2m/index/year=2016/items.parquet) (0.2 MB) |
| year=2017 | 103 | 2017-02-15 | 2017-12-26 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s042-2m/index/year=2017/items.parquet) (0.2 MB) |
| year=2018 | 136 | 2018-02-12 | 2018-12-30 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s042-2m/index/year=2018/items.parquet) (0.2 MB) |
| year=2019 | 77 | 2019-01-14 | 2019-11-20 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s042-2m/index/year=2019/items.parquet) (0.2 MB) |
| year=2020 | 241 | 2020-01-19 | 2020-12-11 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s042-2m/index/year=2020/items.parquet) (0.3 MB) |
| year=2021 | 55 | 2021-01-29 | 2021-10-06 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s042-2m/index/year=2021/items.parquet) (0.1 MB) |
| year=2022 | 11 | 2022-03-21 | 2022-09-25 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s042-2m/index/year=2022/items.parquet) (0.1 MB) |
| year=2023 | 42 | 2023-01-18 | 2023-10-05 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s042-2m/index/year=2023/items.parquet) (0.1 MB) |
| year=2024 | 5,019 | 2024-01-27 | 2024-12-31 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s042-2m/index/year=2024/items.parquet) (5.0 MB) |
| year=2025 | 19,754 | 2025-01-01 | 2025-11-24 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s042-2m/index/year=2025/items.parquet) (20.5 MB) |

## Known limitations

The limits every strip collection shares, and its suitable and unsuitable uses, are in
the [project README](../README.md#uses-and-limits). Specific to this collection:

- Alaska strips acquired from June 2022 on are not public, because of the licence of the source imagery (EOCL).
- In every row, PGC's item gives `proj:code`, `proj:shape`, `proj:transform` and `proj:bbox` as null. Read the grid from the COG itself there.
<!-- 26,350 rows have all four null:
SELECT count(*) FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s042-2m/index/year=*/items.parquet', hive_partitioning = false) HAVING count(*) FILTER (WHERE "proj:code" IS NULL AND "proj:shape" IS NULL AND "proj:transform" IS NULL AND "proj:bbox" IS NULL) <> 26350
-->

## Provenance

Built from every item JSON under PGC's [static STAC catalog](https://pgc-opendata-dems.s3.us-west-2.amazonaws.com/arcticdem/strips/s2s042/2m.json) for this
collection (26,350 items; the newest `published` date is 2026-12-24).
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

PGC's products guide gives no citation for s2s042. Its citation for release s2s041 is below; name s2s042 where you use it:

> Porter, C., Howat, I., Noh, M.J., Husby, E., Khuvis, S., Danish, E., Tomko, K., Gardiner, J., Negrete, A., Yadav, B., Klassen, J., Kelleher, C., Cloutier, M., Bakker, J., Enos, J., Arnold, G., Bauer, G., and Morin, P., 2023, “ArcticDEM – Strips, Version 4.1”, https://doi.org/10.7910/DVN/3VDC4W, Harvard Dataverse, V1, [Date Accessed].

Contact for this catalog: nissim@radiant.earth.
