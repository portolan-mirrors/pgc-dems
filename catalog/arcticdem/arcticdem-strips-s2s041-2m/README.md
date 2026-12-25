# ArcticDEM DEM strips, version s2s041, 2m

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s041-2m/collection.json) · [Source repository](https://github.com/portolan-mirrors/pgc-dems) · [Report a problem](https://github.com/portolan-mirrors/pgc-dems/issues) · [Hosting repository](https://source.coop/portolan-mirrors/pgc-dems)

> Agents and scripts: read [AGENTS.md](AGENTS.md) first. It has the column quirks and
> queries that were run against the published files.

An index of the 606,436 ArcticDEM strip DEM segments of version s2s041 that PGC has published as open data, one row per segment, as STAC-GeoParquet. A strip is a 2 m digital surface model extracted from one stereo pair of Vantor satellite images, so it keeps that pair's acquisition date: the strips here run from 2007-11-25 to 2024-12-31. Each row links the files in PGC's public AWS bucket (4,245,051 files, 276.5 TB); nothing is copied. The index is split into one Hive partition per acquisition year. Query it at `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s041-2m/index/year=*/items.parquet`.

## What the data is

Each row is one strip DEM segment: a 2 m digital surface model in metres above the
WGS84 ellipsoid, from one stereo pair of WorldView or GeoEye images. The guide's naming key is
`SETSM_<version>_<sensor>_<date>_<image 1>_<image 2>_<resolution>_<segment>`; ids of strips built
with SETSM's Local Surface Fitting also carry `_lsf` before the segment (`..._2m_lsf_seg1`, where
`pgc:is_lsf` is true). The segments of this collection link these files from `assets`:
<!-- An id has _lsf exactly where pgc:is_lsf is true:
SELECT id FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s041-2m/index/year=*/items.parquet', hive_partitioning = false)
WHERE regexp_matches(id, '_lsf_seg[0-9]+$') IS DISTINCT FROM "pgc:is_lsf" LIMIT 1
-->

| Asset | File | What it is (from PGC's guide) |
|---|---|---|
| `dem` | `*_dem.tif` | 32-bit floating point elevation raster. The primary file |
| `mask` | `*_bitmask.tif` | 3-bit raster of data quality masks: edge, water and cloud |
| `matchtag` | `*_matchtag.tif` | 1 where a pixel came from a stereo match, 0 where interpolated |
| `hillshade` | `*_dem_10m_shade.tif` | 8-bit hillshade at 10 m |
| `hillshade_masked` | `*_dem_10m_shade_masked.tif` | The hillshade with the bitmask applied |
| `metadata` | `*_mdf.txt` | Metadata text file |
| `readme` | `*_readme.txt` | File contents and data disclaimer |

Strips are in NSIDC Sea Ice Polar Stereographic North (EPSG:3413). From s2s040 on, the strip DEM rasters are not masked: apply the
`mask` bitmask yourself where you need the quality filter.

Release s2s041 dates from October 2022 (data mask included, not applied; improved scene merging). Release s2s042 adds mostly recent strips beside it, so query both for a full record. Strips keep their acquisition date: use them for change over time. How strips, mosaics, versions and resolutions relate is in the [catalog README](../../README.md#strips-and-mosaics).

## Quickstart

A time series at one point on Jakobshavn Isbrae (Sermeq Kujalleq), the fastest glacier in Greenland: the five most recent years with strips there, with the count and the best match-point density of each year (drop the `LIMIT` for every year):

```sql
INSTALL httpfs; LOAD httpfs; INSTALL spatial; LOAD spatial;
SET s3_region = 'us-west-2';
SELECT year, count(*) AS strips, max("pgc:valid_area_matchtag_density") AS best_matchtag
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s041-2m/index/year=*/items.parquet', hive_partitioning = true)
WHERE bbox.xmin <= -49.9 AND bbox.xmax >= -49.9 AND bbox.ymin <= 69.17 AND bbox.ymax >= 69.17
  AND ST_Intersects(geometry, ST_Point(-49.9, 69.17))
GROUP BY year ORDER BY year DESC LIMIT 5;
```

The best strips of 2024 by match-point density, with the URL of each DEM COG and its size:

```sql
INSTALL httpfs; LOAD httpfs;
SELECT id, datetime, "pgc:valid_area_matchtag_density" AS matchtag,
       assets.dem.href AS dem, assets.dem."file:size" AS bytes
FROM read_parquet('https://data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s041-2m/index/year=2024/items.parquet')
WHERE "pgc:valid_area_percent" > 0.9
ORDER BY matchtag DESC LIMIT 5;
```

Open any linked COG with GDAL, rasterio or another COG reader. PGC's bucket allows anonymous
reads, range requests and cross-origin requests from any origin.

## Checksums

Of the 4,245,051 files this collection links (276.5 TB), 3,008,467 carry
an MD5 `file:checksum` (4.9 TB); the rest are multipart objects with only
`file:size`. The [project README](../README.md#checksums) explains why.

## Visuals

- **Strip density, then strips by acquisition year** (default)
- **Strip density, then strips by match-point density**

Each style's description is the `description` of its asset with the `style` role in [collection.json](collection.json).

## Schema

One row per PGC item, in [stac-geoparquet](https://github.com/stac-utils/stac-geoparquet) form,
with 47 columns. Their names, types and descriptions are in `table:columns`
of [collection.json](collection.json); the [project README](../README.md#columns) describes them
once for all strips. Every column has a value in all 606,436 rows except these, with the rows that have one: `pgc:avg_convergence_angle` (606,424), `pgc:avg_expected_height_accuracy` (606,424), `proj:bbox` (605,596), `proj:centroid` (605,596), `proj:code` (605,596), `proj:epsg` (840), `proj:geometry` (605,596), `proj:shape` (605,596), `proj:transform` (605,596).

## Partitions

| Partition | Rows | First | Last | File |
|---|---:|---|---|---|
| year=2007 | 1 | 2007-11-25 | 2007-11-25 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s041-2m/index/year=2007/items.parquet) (0.1 MB) |
| year=2008 | 720 | 2008-02-15 | 2008-11-12 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s041-2m/index/year=2008/items.parquet) (1.0 MB) |
| year=2009 | 851 | 2009-02-03 | 2009-12-31 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s041-2m/index/year=2009/items.parquet) (1.1 MB) |
| year=2010 | 15,551 | 2010-01-12 | 2010-11-22 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s041-2m/index/year=2010/items.parquet) (18.0 MB) |
| year=2011 | 27,411 | 2011-01-23 | 2011-12-29 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s041-2m/index/year=2011/items.parquet) (31.6 MB) |
| year=2012 | 27,839 | 2012-01-12 | 2012-12-27 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s041-2m/index/year=2012/items.parquet) (33.7 MB) |
| year=2013 | 33,950 | 2013-01-03 | 2013-12-31 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s041-2m/index/year=2013/items.parquet) (42.4 MB) |
| year=2014 | 33,060 | 2014-01-01 | 2014-12-31 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s041-2m/index/year=2014/items.parquet) (40.4 MB) |
| year=2015 | 59,919 | 2015-01-03 | 2015-12-31 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s041-2m/index/year=2015/items.parquet) (71.1 MB) |
| year=2016 | 46,897 | 2016-01-01 | 2016-12-31 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s041-2m/index/year=2016/items.parquet) (57.5 MB) |
| year=2017 | 51,942 | 2017-01-01 | 2017-12-31 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s041-2m/index/year=2017/items.parquet) (63.2 MB) |
| year=2018 | 55,601 | 2018-01-01 | 2018-12-31 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s041-2m/index/year=2018/items.parquet) (65.7 MB) |
| year=2019 | 55,241 | 2019-01-01 | 2019-12-31 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s041-2m/index/year=2019/items.parquet) (66.6 MB) |
| year=2020 | 49,553 | 2020-01-01 | 2020-12-31 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s041-2m/index/year=2020/items.parquet) (61.1 MB) |
| year=2021 | 51,891 | 2021-01-01 | 2021-12-31 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s041-2m/index/year=2021/items.parquet) (62.2 MB) |
| year=2022 | 42,549 | 2022-01-01 | 2022-12-31 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s041-2m/index/year=2022/items.parquet) (51.2 MB) |
| year=2023 | 30,407 | 2023-01-01 | 2023-12-31 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s041-2m/index/year=2023/items.parquet) (38.0 MB) |
| year=2024 | 23,053 | 2024-01-01 | 2024-12-31 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s041-2m/index/year=2024/items.parquet) (29.5 MB) |

## Known limitations

- Alaska strips acquired from June 2022 on are not public, because of the licence of the source imagery (EOCL).
- In 840 of the 606,436 rows, PGC's item gives `proj:code`, `proj:shape`, `proj:transform` and `proj:bbox` as null. All of them give the CRS in the older `proj:epsg` field instead. Read the grid from the COG itself there.
<!-- 840 rows have all four null:
SELECT count(*) FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s041-2m/index/year=*/items.parquet', hive_partitioning = false) HAVING count(*) FILTER (WHERE "proj:code" IS NULL AND "proj:shape" IS NULL AND "proj:transform" IS NULL AND "proj:bbox" IS NULL) <> 840
-->
<!-- 840 of them have a proj:epsg:
SELECT count(*) FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s041-2m/index/year=*/items.parquet', hive_partitioning = false) HAVING count(*) FILTER (WHERE "proj:code" IS NULL AND "proj:shape" IS NULL AND "proj:transform" IS NULL AND "proj:bbox" IS NULL AND "proj:epsg" IS NOT NULL) <> 840
-->
- 1 asset href in PGC's items name a file the bucket does not hold (HTTP 404). They keep the publisher's href and have no `file:size`:
  - <https://pgc-opendata-dems.s3.us-west-2.amazonaws.com/arcticdem/strips/s2s041/2m/n68w034/SETSM_s2s041_WV02_20230920_10300100ED6FBF00_10300100EE0F3700_2m_seg1_dem_10m_shade_masked.tif>

The limits all strips share are in the [project README](../README.md#uses-and-limits).

## Provenance

Built from every item JSON under PGC's [static STAC catalog](https://pgc-opendata-dems.s3.us-west-2.amazonaws.com/arcticdem/strips/s2s041/2m.json) for this
collection (606,436 items; the newest `published` date is 2025-04-14), by the
method in the [project README](../README.md#provenance). A [daily job](https://github.com/portolan-mirrors/pgc-dems/blob/main/.github/workflows/sync.yml)
rebuilds the cells PGC changes; this collection's index or another file hosted for it (such
as its overview) last changed on 2026-12-25.

## Licence and citation

CC BY 4.0 ([legal code](https://creativecommons.org/licenses/by/4.0/legalcode)). Acknowledge PGC in any published work with: "DEMs provided by the Polar Geospatial Center under NSF-OPP awards 1043681, 1559691, 1542736, 1810976, and 2129685."
The [project README](../README.md#licence-and-citation) has the rest of PGC's acknowledgement
policy. Cite:

> Porter, C., Howat, I., Noh, M.J., Husby, E., Khuvis, S., Danish, E., Tomko, K., Gardiner, J., Negrete, A., Yadav, B., Klassen, J., Kelleher, C., Cloutier, M., Bakker, J., Enos, J., Arnold, G., Bauer, G., and Morin, P., 2023, “ArcticDEM – Strips, Version 4.1”, https://doi.org/10.7910/DVN/3VDC4W, Harvard Dataverse, V1, [Date Accessed].

Contact for this catalog: nissim@radiant.earth.
