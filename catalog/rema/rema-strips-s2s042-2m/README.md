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

| Asset | File | What it is (from PGC's guide) |
|---|---|---|
| `dem` | `*_dem.tif` | 32-bit floating point elevation raster. The primary file |
| `mask` | `*_bitmask.tif` | 3-bit raster of data quality masks: edge, water and cloud |
| `matchtag` | `*_matchtag.tif` | 1 where a pixel came from a stereo match, 0 where interpolated |
| `hillshade` | `*_dem_10m_shade.tif` | 8-bit hillshade at 10 m |
| `hillshade_masked` | `*_dem_10m_shade_masked.tif` | The hillshade with the bitmask applied |
| `metadata` | `*_mdf.txt` | Metadata text file |
| `readme` | `*_readme.txt` | File contents and data disclaimer |

Strips are in Antarctic Polar Stereographic (EPSG:3031). From s2s040 on, the strip DEM rasters are not masked: apply the
`mask` bitmask yourself where you need the quality filter.

Release s2s042 is not in PGC's products guide yet; every item's `published` date is 2026-12-24. It adds mostly recent strips beside s2s041 rather than replacing it, so query both for a full record. Strips keep their acquisition date: use them for change over time. How strips, mosaics, versions and resolutions relate is in the [catalog README](../../README.md#strips-and-mosaics).

## Quickstart

Strips per sensor code in the last two years, from the id: a single satellite (`WV01`, `WV02`, `WV03`, `GE01`) for in-track pairs, or a cross-track pair code such as `W1W2`, counted on its own:

```sql
INSTALL httpfs; LOAD httpfs;
SET s3_region = 'us-west-2';
SELECT split_part(id, '_', 3) AS sensor, year, count(*) AS strips
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s042-2m/index/year=*/items.parquet', hive_partitioning = true)
WHERE year >= 2025
GROUP BY ALL ORDER BY year DESC, strips DESC;
```

Open any linked COG with GDAL, rasterio or another COG reader. PGC's bucket allows anonymous
reads, range requests and cross-origin requests from any origin.

## Checksums

Of the 164,143 files this collection links (13.6 TB), 107,237 carry
an MD5 `file:checksum` (163 GB); the rest are multipart objects with only
`file:size`. The [project README](../README.md#checksums) explains why.

## Visuals

- **Strip density, then strips by acquisition year** (default)
- **Strip density, then strips by match-point density**

Each style's description is the `description` of its asset with the `style` role in [collection.json](collection.json).

## Schema

One row per PGC item, in [stac-geoparquet](https://github.com/stac-utils/stac-geoparquet) form,
with 45 columns. Their names, types and descriptions are in `table:columns`
of [collection.json](collection.json); the [project README](../README.md#columns) describes them
once for all strips. Every column has a value in all 23,449 rows except these, with the rows that have one: `gsd` (none), `proj:bbox` (none), `proj:code` (none), `proj:shape` (none), `proj:transform` (none).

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

- In every row, PGC's item gives `proj:code`, `proj:shape`, `proj:transform` and `proj:bbox` as null. Read the grid from the COG itself there.
<!-- 23,449 rows have all four null:
SELECT count(*) FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s042-2m/index/year=*/items.parquet', hive_partitioning = false) HAVING count(*) FILTER (WHERE "proj:code" IS NULL AND "proj:shape" IS NULL AND "proj:transform" IS NULL AND "proj:bbox" IS NULL) <> 23449
-->

The limits all strips share are in the [project README](../README.md#uses-and-limits).

## Provenance

Built from every item JSON under PGC's [static STAC catalog](https://pgc-opendata-dems.s3.us-west-2.amazonaws.com/rema/strips/s2s042/2m.json) for this
collection (23,449 items; the newest `published` date is 2026-12-24), by the
method in the [project README](../README.md#provenance). A [daily job](https://github.com/portolan-mirrors/pgc-dems/blob/main/.github/workflows/sync.yml)
rebuilds the cells PGC changes; this collection's index or another file hosted for it (such
as its overview) last changed on 2026-12-25.

## Licence and citation

CC BY 4.0 ([legal code](https://creativecommons.org/licenses/by/4.0/legalcode)). Acknowledge PGC in any published work with: "DEMs provided by the Byrd Polar and Climate Research Center and the Polar Geospatial Center under NSF-OPP awards 1043681, 1542736, 1543501, 1559691, 1810976, and 2129685."
The [project README](../README.md#licence-and-citation) has the rest of PGC's acknowledgement
policy. Cite:

PGC's products guide gives no citation for s2s042. Its citation for release s2s041 is below; name s2s042 where you use it:

> Howat, Ian, et al., 2022, “The Reference Elevation Model of Antarctica – Strips, Version 4.1”, https://doi.org/10.7910/DVN/X7NDNY, Harvard Dataverse, V1, [Date Accessed].

Contact for this catalog: nissim@radiant.earth.
