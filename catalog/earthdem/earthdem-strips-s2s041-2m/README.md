# EarthDEM DEM strips, version s2s041, 2m

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/pgc-dems/earthdem/earthdem-strips-s2s041-2m/collection.json) · [Source repository](https://github.com/portolan-mirrors/pgc-dems) · [Report a problem](https://github.com/portolan-mirrors/pgc-dems/issues) · [Hosting repository](https://source.coop/portolan-mirrors/pgc-dems)

> Agents and scripts: read [AGENTS.md](AGENTS.md) first. It has the column quirks and
> queries that were run against the published files.

An index of the 4,730 EarthDEM strip DEM segments of version s2s041 that PGC has published as open data, one row per segment, as STAC-GeoParquet. A strip is a 2 m digital surface model extracted from one stereo pair of Vantor satellite images, so it keeps that pair's acquisition date: the strips here run from 2008-02-08 to 2021-11-04. This is only the publicly released part of EarthDEM, around the Great Lakes of North America; PGC restricts the rest. Each row links the files in PGC's public AWS bucket (33,110 files, 2.4 TB); nothing is copied. The index is split into one Hive partition per acquisition year. Query it at `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/earthdem/earthdem-strips-s2s041-2m/index/year=*/items.parquet`.

## What the data is

Each row is one strip DEM segment: a 2 m digital surface model in metres above the
WGS84 ellipsoid, from one stereo pair of WorldView or GeoEye images. The guide's naming key is
`SETSM_<version>_<sensor>_<date>_<image 1>_<image 2>_<resolution>_<segment>`; ids of strips built
with SETSM's Local Surface Fitting also carry `_lsf` before the segment (`..._2m_lsf_seg1`, where
`pgc:is_lsf` is true). The segments of this collection link these files from `assets`:
<!-- An id has _lsf exactly where pgc:is_lsf is true:
SELECT id FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/earthdem/earthdem-strips-s2s041-2m/index/year=*/items.parquet', hive_partitioning = false)
WHERE regexp_matches(id, '_lsf_seg[0-9]+$') IS DISTINCT FROM "pgc:is_lsf" LIMIT 1
-->

| Asset | File | What it is (from PGC's guide) | Rows with it |
|---|---|---|---:|
| `dem` | `*_dem.tif` | 32-bit floating point elevation raster. The primary file | 4,730 |
| `mask` | `*_bitmask.tif` | 3-bit raster of data quality masks: edge, water and cloud | 4,730 |
| `matchtag` | `*_matchtag.tif` | 1 where a pixel came from a stereo match, 0 where interpolated | 4,730 |
| `hillshade` | `*_dem_10m_shade.tif` | 8-bit hillshade at 10 m | 4,730 |
| `hillshade_masked` | `*_dem_10m_shade_masked.tif` | The hillshade with the bitmask applied | 4,730 |
| `metadata` | `*_mdf.txt` | Metadata text file | 4,730 |
| `readme` | `*_readme.txt` | File contents and data disclaimer | 4,730 |

Strips are in the UTM zone of each strip (WGS84). From s2s040 on, the strip DEM rasters are not masked: apply the
`mask` bitmask yourself where you need the quality filter.

Release s2s041 dates from October 2022 (data mask included, not applied; improved scene merging). Strips keep their acquisition date: use them for change over time. How strips, mosaics, versions and resolutions relate is in the [catalog README](../../README.md#strips-and-mosaics).

## Quickstart

Strips per UTM zone (`proj:code`), the CRS each COG is in:

```sql
INSTALL httpfs; LOAD httpfs;
SET s3_region = 'us-west-2';
SELECT "proj:code" AS crs, count(*) AS strips, round(sum(assets.dem."file:size") / 1e9, 1) AS dem_gb
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/earthdem/earthdem-strips-s2s041-2m/index/year=*/items.parquet', hive_partitioning = false)
GROUP BY crs ORDER BY strips DESC;
```

The best strips of 2021 by match-point density, with the URL of each DEM COG and its size:

```sql
INSTALL httpfs; LOAD httpfs;
SELECT id, datetime, "pgc:valid_area_matchtag_density" AS matchtag,
       assets.dem.href AS dem, assets.dem."file:size" AS bytes
FROM read_parquet('https://data.source.coop/portolan-mirrors/pgc-dems/earthdem/earthdem-strips-s2s041-2m/index/year=2021/items.parquet')
WHERE "pgc:valid_area_percent" > 0.9
ORDER BY matchtag DESC LIMIT 5;
```

Open any linked COG with GDAL, rasterio or another COG reader. PGC's bucket allows anonymous
reads, range requests and cross-origin requests from any origin.

## Checksums

Of the 33,110 files this collection links (2.4 TB), 23,570 carry
an MD5 `file:checksum` (40 GB); the rest are multipart objects with only
`file:size`. The [project README](../README.md#checksums) explains why.

## Visuals

- **Strip density, then strips by acquisition year** (default): Below zoom 7, the overview COG: how many strips cover each 2.4 km pixel. From zoom 6, each strip footprint is coloured by the year of its stereo pair (`year`).
- **Strip density, then strips by match-point density**: Below zoom 7, the strip-density overview. From zoom 6, each strip is coloured by `matchtag`, the share of its valid pixels that SETSM matched rather than interpolated. PGC recommends filtering on this field for the highest quality strips.

## Schema

One row per PGC item, in [stac-geoparquet](https://github.com/stac-utils/stac-geoparquet) form.
Each column's description is in `table:columns` of [collection.json](collection.json) and in the
[project README](../README.md#columns). The columns of this index, and how many of its
4,730 rows give each a value:

| Column | Type | Rows with a value |
|---|---|---:|
| `assets` | `struct` | 4,730 |
| `bbox` | `struct` | 4,730 |
| `collection` | `string` | 4,730 |
| `geometry` | `geometry` | 4,730 |
| `id` | `string` | 4,730 |
| `links` | `list<struct>` | 4,730 |
| `stac_extensions` | `list<string>` | 4,730 |
| `stac_version` | `string` | 4,730 |
| `type` | `string` | 4,730 |
| `constellation` | `string` | 4,730 |
| `created` | `timestamp with time zone` | 4,730 |
| `datetime` | `timestamp with time zone` | 4,730 |
| `description` | `string` | 4,730 |
| `end_datetime` | `timestamp with time zone` | 4,730 |
| `gsd` | `int64` | 4,730 |
| `instruments` | `list<string>` | 4,730 |
| `license` | `string` | 4,730 |
| `pgc:avg_convergence_angle` | `double` | 4,730 |
| `pgc:avg_expected_height_accuracy` | `double` | 4,730 |
| `pgc:avg_sun_elevs` | `list<double>` | 4,730 |
| `pgc:cloud_area_percent` | `double` | 4,730 |
| `pgc:cloud_area_sqkm` | `double` | 4,730 |
| `pgc:geocell` | `string` | 4,730 |
| `pgc:image_ids` | `list<string>` | 4,730 |
| `pgc:is_lsf` | `boolean` | 4,730 |
| `pgc:is_xtrack` | `boolean` | 4,730 |
| `pgc:masked_matchtag_density` | `double` | 4,730 |
| `pgc:pairname` | `string` | 4,730 |
| `pgc:rmse` | `double` | 4,730 |
| `pgc:s2s_version` | `string` | 4,730 |
| `pgc:setsm_version` | `string` | 4,730 |
| `pgc:stripdemid` | `string` | 4,730 |
| `pgc:valid_area_matchtag_density` | `double` | 4,730 |
| `pgc:valid_area_percent` | `double` | 4,730 |
| `pgc:valid_area_sqkm` | `double` | 4,730 |
| `pgc:water_area_percent` | `double` | 4,730 |
| `pgc:water_area_sqkm` | `double` | 4,730 |
| `proj:bbox` | `list<double>` | 4,730 |
| `proj:centroid` | `struct` | 4,730 |
| `proj:code` | `string` | 4,730 |
| `proj:geometry` | `geometry` | 4,730 |
| `proj:shape` | `list<int64>` | 4,730 |
| `proj:transform` | `list<double>` | 4,730 |
| `published` | `timestamp with time zone` | 4,730 |
| `start_datetime` | `timestamp with time zone` | 4,730 |
| `title` | `string` | 4,730 |
| `year` | `integer` | 4,730 (Hive partition key, with `hive_partitioning = true`) |

## Partitions

| Partition | Rows | First | Last | File |
|---|---:|---|---|---|
| year=2008 | 37 | 2008-02-08 | 2008-10-20 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/earthdem/earthdem-strips-s2s041-2m/index/year=2008/items.parquet) (0.1 MB) |
| year=2009 | 70 | 2009-01-11 | 2009-12-30 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/earthdem/earthdem-strips-s2s041-2m/index/year=2009/items.parquet) (0.2 MB) |
| year=2010 | 93 | 2010-01-02 | 2010-12-22 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/earthdem/earthdem-strips-s2s041-2m/index/year=2010/items.parquet) (0.2 MB) |
| year=2011 | 58 | 2011-01-17 | 2011-12-26 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/earthdem/earthdem-strips-s2s041-2m/index/year=2011/items.parquet) (0.2 MB) |
| year=2012 | 190 | 2012-01-05 | 2012-12-28 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/earthdem/earthdem-strips-s2s041-2m/index/year=2012/items.parquet) (0.3 MB) |
| year=2013 | 151 | 2013-01-03 | 2013-12-19 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/earthdem/earthdem-strips-s2s041-2m/index/year=2013/items.parquet) (0.3 MB) |
| year=2014 | 150 | 2014-01-06 | 2014-12-29 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/earthdem/earthdem-strips-s2s041-2m/index/year=2014/items.parquet) (0.3 MB) |
| year=2015 | 282 | 2015-01-16 | 2015-12-06 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/earthdem/earthdem-strips-s2s041-2m/index/year=2015/items.parquet) (0.4 MB) |
| year=2016 | 407 | 2016-01-05 | 2016-12-28 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/earthdem/earthdem-strips-s2s041-2m/index/year=2016/items.parquet) (0.6 MB) |
| year=2017 | 938 | 2017-01-01 | 2017-12-31 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/earthdem/earthdem-strips-s2s041-2m/index/year=2017/items.parquet) (1.3 MB) |
| year=2018 | 687 | 2018-01-01 | 2018-12-30 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/earthdem/earthdem-strips-s2s041-2m/index/year=2018/items.parquet) (1.0 MB) |
| year=2019 | 674 | 2019-01-04 | 2019-12-31 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/earthdem/earthdem-strips-s2s041-2m/index/year=2019/items.parquet) (1.0 MB) |
| year=2020 | 580 | 2020-01-01 | 2020-12-29 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/earthdem/earthdem-strips-s2s041-2m/index/year=2020/items.parquet) (0.9 MB) |
| year=2021 | 413 | 2021-01-04 | 2021-11-04 | [items.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/earthdem/earthdem-strips-s2s041-2m/index/year=2021/items.parquet) (0.6 MB) |

## Known limitations

The limits every strip collection shares, and its suitable and unsuitable uses, are in
the [project README](../README.md#uses-and-limits). Specific to this collection:

- Only the public Great Lakes subset of EarthDEM is here; PGC restricts the rest to eligible US federal users.

## Provenance

Built from every item JSON under PGC's [static STAC catalog](https://pgc-opendata-dems.s3.us-west-2.amazonaws.com/earthdem/strips/s2s041/2m.json) for this
collection (4,730 items; the newest `published` date is 2022-04-15).
The method, and the two repairs made to PGC's items, are in the
[project README](../README.md#provenance).

## How this catalog stays current

A [daily job](https://github.com/portolan-mirrors/pgc-dems/blob/main/.github/workflows/sync.yml) compares PGC's per-cell catalog ETags
with the last sync and rebuilds only the cells that changed. This collection's index last changed
on 2026-12-25 (its `updated`).

## Licence, acknowledgement and citation

CC BY 4.0 ([legal code](https://creativecommons.org/licenses/by/4.0/legalcode)). PGC's [acknowledgement policy](https://www.pgc.umn.edu/guides/user-services/acknowledgement-policy/) requires an
acknowledgement in any published work. For these DEMs:

> Geospatial support for this work provided by the Polar Geospatial Center under NSF-OPP awards 1043681, 1559691, 2129685, and 2434541.





For figures, the policy asks for: "DEM(s) created by the Polar Geospatial Center from Vantor imagery." Citation:

> Porter, Claire; Howat, Ian; Husby, Erik; Noh, Myoung-Jon; Khuvis, Samuel; Danish, Evan; Tomko, Karen; Gardiner, Judith; Negrete, Adelaide; Yadav, Bidhyananda; Klassen, James; Kelleher, Cole; Cloutier, Michael; Bakker, Jesse; Power, Devin; Enos, Jeremy; Arnold, Galen; Bauer, Greg; Morin, Paul, 2024, “EarthDEM – Strips, Version 4.1”, https://doi.org/10.7910/DVN/YJAH5X, Harvard Dataverse, V1, [Date Accessed].

Contact for this catalog: nissim@radiant.earth.
