# ArcticDEM DEM strips, version s2s041, 2m

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s041-2m/collection.json) · [Source repository](https://github.com/portolan-mirrors/pgc-dems) · [Report a problem](https://github.com/portolan-mirrors/pgc-dems/issues) · [Hosting repository](https://source.coop/portolan-mirrors/pgc-dems)

> Agents and scripts: read [AGENTS.md](AGENTS.md) first. It has the column quirks and
> queries that were run against the published files.

An index of the 606,436 ArcticDEM strip DEM segments of version s2s041 that PGC has published as open data, one row per segment, as STAC-GeoParquet. A strip is a 2 m digital surface model extracted from one stereo pair of Vantor satellite images, so it keeps that pair's acquisition date: the strips here run from 2007-11-25 to 2024-12-31. Each row links the files in PGC's public AWS bucket (4,245,051 files, 276.5 TB); nothing is copied. The index is split into one Hive partition per acquisition year. Query it at `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s041-2m/index/year=*/items.parquet`.

## What the data is

Each row is one strip DEM segment: a 2 m digital surface model in metres above the
WGS84 ellipsoid, from one stereo pair of WorldView or GeoEye images. The guide's naming key is
`SETSM_<version>_<sensor>_<date>_<image 1>_<image 2>_<resolution>_<segment>`. Each segment has
these files, linked from `assets`:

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

## Strips and mosaics

PGC publishes two kinds of DEM. Its [products guide](https://www.pgc.umn.edu/guides/stereo-derived-elevation-models/pgc-dem-products-arcticdem-rema-and-earthdem/) explains the difference:
"The DEM strips are extracted from Vantor WorldView-1, WorldView-2 and WorldView-3 imagery and correspond to specific times and dates, being especially valuable for time-sensitive analyses. The mosaic tiles are most currently compiled using a median-style mosaicking method, which provides the median value of elevations from repeat strip DEMs at each pixel, with filtering applied to remove outliers." It adds: "Mosaics are not intended for temporal research and are most valuable for visualizations and comprehensive coverage."

- **Strips** are 2 m only. Each strip DEM segment comes from one stereo pair and has its
  acquisition time, a match-point raster (`matchtag`), a quality bitmask (`mask`), a 10 m
  hillshade and metadata text files. Use them to measure change between dates. The guide says
  strips are not registered to altimetry (no ground control).
- **Mosaics** are tiles built from the whole stack of strips. They come at 2 m (50 by 50 km
  subtiles) and at 10 m and 32 m (100 by 100 km tiles), with rasters of the median absolute
  deviation, the count of contributing DEMs and the date range of each pixel (from v4.1 and
  REMA v2.0). Mosaics are registered and edited (water flattening, blunder filtering); see the
  guide's methodology section.

### Versions

| Product | Version | PGC's release | Method | In this catalog |
|---|---|---|---|---|
| Strips, all projects | s2s042 | Not in the products guide yet; every item's `published` date is 2026-12-24 | Not described yet | ArcticDEM, REMA |
| Strips, all projects | s2s041 | October 2022 | Data mask included, not applied; improved scene merging | ArcticDEM, REMA, EarthDEM |
| ArcticDEM mosaic | v4.1 | July 2023 | Median-style | 2, 10, 32 m |
| ArcticDEM mosaic | v3.0 | September 2018 | Manual selection | 2, 10, 32 m |
| REMA mosaic | v2.0 | October 2022 | Median-style | 2, 10, 32 m |

The guide says: "Current DEM strips supercede all previous versions." It was written before
s2s042, a new release in PGC's bucket and STAC that the guide does not yet describe. Most of its
strips were acquired in 2024 and 2025 (see each strip collection's partitions), so it adds recent
strips rather than reprocessing s2s041, and both are mirrored. PGC still serves ArcticDEM mosaic
v3.0 beside v4.1, so both are mirrored too.
<!-- Most arcticdem-strips-s2s042-2m strips were acquired in 2024 or 2025:
SELECT count(*) FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s042-2m/index/year=*/items.parquet', hive_partitioning = false)
HAVING count(*) FILTER (WHERE year(datetime) IN (2024, 2025)) * 2 <= count(*)
-->
<!-- Most rema-strips-s2s042-2m strips were acquired in 2024 or 2025:
SELECT count(*) FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s042-2m/index/year=*/items.parquet', hive_partitioning = false)
HAVING count(*) FILTER (WHERE year(datetime) IN (2024, 2025)) * 2 <= count(*)
-->

## Quickstart

Count the strips per year, over all partitions:

```sql
INSTALL httpfs; LOAD httpfs;
SET s3_region = 'us-west-2';
SELECT year, count(*) AS strips
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s041-2m/index/year=*/items.parquet', hive_partitioning = true)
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

Each asset in the index carries `file:size`, from a listing of PGC's bucket. Where S3 holds the
object as a single part, its ETag is the MD5 of the bytes, so the asset also carries that MD5 as
`file:checksum` (multihash prefix `d50110`). Multipart objects have no digest from S3, and PGC's
STAC carries none, so they have only `file:size`: hashing them would mean reading the whole
276.5 TB here. Of the 4,245,051 linked files, 3,008,467 carry an MD5
(4.9 TB).

## Visuals

- **Strip density, then strips by acquisition year** (default): Below zoom 7, the overview COG: how many strips cover each 2.4 km pixel. From zoom 6, each strip footprint is coloured by the year of its stereo pair (`year`).
- **Strip density, then strips by match-point density**: Below zoom 7, the strip-density overview. From zoom 6, each strip is coloured by `matchtag`, the share of its valid pixels that SETSM matched rather than interpolated. PGC recommends filtering on this field for the highest quality strips.

## Schema

The index follows [stac-geoparquet](https://github.com/stac-utils/stac-geoparquet): one row per
publisher item, with its properties as top-level columns, `assets` as a struct (one field per
asset key) and `links` as a list of structs.
Values are as PGC wrote them, plus `file:size` and `file:checksum` on each asset.

| Column | Type | Description |
|---|---|---|
| `assets` | `struct` | The segment's files, each with `href`, `type`, `roles`, `title`, the alternate `s3` href, `file:size` and, for single-part objects, `file:checksum`: `dem` (elevation COG, float32, nodata -9999), `mask` (bitmask COG), `matchtag` (match-point COG), `hillshade` and `hillshade_masked` (10 m hillshade COGs), `metadata` (`*_mdf.txt`) and `readme`. |
| `bbox` | `struct` | Bounding box of `geometry`, in degrees (`xmin`, `ymin`, `xmax`, `ymax`). It is the GeoParquet covering column, so a filter on it skips row groups. A footprint across the antimeridian has a bbox from -180 to 180. |
| `collection` | `string` | The publisher's collection id, the same as this collection's id. |
| `geometry` | `geometry` | Footprint in OGC:CRS84 longitude and latitude, as PGC wrote it. A footprint across the antimeridian is a MultiPolygon split at 180 degrees. |
| `id` | `string` | The strip DEM segment id (PGC's `dem_id`): `SETSM_<version>_<sensor>_<date>_<image 1>_<image 2>_<resolution>_seg<n>`. Unique per row. |
| `links` | `list<struct>` | The publisher's links for the item, including `self` (its item JSON in PGC's bucket) and `parent` (the geocell or supertile catalog). |
| `stac_extensions` | `list<string>` | Schema URLs of the extensions the item uses: PGC's projection v2.0.0 and alternate-assets v1.2.0, plus file v2.1.0, added here for `file:size` and `file:checksum`. |
| `stac_version` | `string` | STAC version of the publisher's item. |
| `type` | `string` | STAC object type. `Feature` in every row. |
| `constellation` | `string` | `maxar` in every row: the source imagery is from the Maxar (now Vantor) constellation. |
| `created` | `timestamp with time zone` | The item's `created` time as PGC wrote it. The guide defines the DEM's creation date as the date of scenes2strips processing (strips) or the tile's creation (mosaics). |
| `datetime` | `timestamp with time zone` | Equal to `start_datetime`, the earlier image's acquisition, in every row. Sets the `year` partition. The date in `id` can be a day earlier. |
| `description` | `string` | PGC's one-line description of the product, the same in every row. |
| `end_datetime` | `timestamp with time zone` | Latest acquisition time of the pair's images, UTC. |
| `gsd` | `double` | Ground sample distance of the DEM in metres (PGC's `gsd`). Null in many strip items; the resolution is also in the id and the collection id. |
| `instruments` | `list<string>` | The Vantor sensors that collected image 1 and image 2 (PGC's `sensor1`, `sensor2`), for example `WV01`. |
| `license` | `string` | SPDX licence id PGC wrote in each item, `CC-BY-4.0`. |
| `pgc:avg_convergence_angle` | `double` | Average convergence angle in degrees of the stereo pairs merged into the segment. |
| `pgc:avg_expected_height_accuracy` | `double` | Average expected height accuracy in metres of the stereo pairs merged into the segment. |
| `pgc:avg_sun_elevs` | `list<double>` | Average sun elevation in degrees of image 1 and of image 2, over the scenes merged into the segment. |
| `pgc:cloud_area_percent` | `double` | Share of data pixels flagged as potential cloud, as a fraction from 0 to 1 (the guide calls it a percent). |
| `pgc:cloud_area_sqkm` | `double` | Area in km² of data pixels the bitmask flags as potential cloud. |
| `pgc:geocell` | `string` | The 1 by 1 degree cell that contains the strip centroid, named by its south-west corner (for example `n72e129`). Also the folder in PGC's bucket. |
| `pgc:image_ids` | `list<string>` | Vantor catalog ids of image 1 and image 2 (PGC's `catalogid1`, `catalogid2`). |
| `pgc:is_lsf` | `boolean` | Whether the strip was built from SETSM results run through SETSM's Local Surface Fitting module. |
| `pgc:is_xtrack` | `boolean` | Whether the pair is cross-track imagery (otherwise in-track). |
| `pgc:masked_matchtag_density` | `double` | Match-point density of the DEM after masking. The guide does not define this field; compare `pgc:valid_area_matchtag_density`. |
| `pgc:pairname` | `string` | Identifier for the stereo pair: `<sensor>_<date>_<image 1>_<image 2>`. A pair sensor code like `W1W2` is a cross-track pair. |
| `pgc:rmse` | `double` | Average RMSE in metres from coregistration of all DEM scenes merged into the segment. |
| `pgc:s2s_version` | `string` | scenes2strips version used to process the strip DEM. |
| `pgc:setsm_version` | `string` | SETSM version used to build the scene DEMs. |
| `pgc:stripdemid` | `string` | Identifier for the stereo pair built with the given SETSM version and resolution. |
| `pgc:valid_area_matchtag_density` | `double` | Share of valid data pixels marked as SETSM match points (PGC's "ratio"). A few rows exceed 1. PGC recommends filtering for high values for the best strips. |
| `pgc:valid_area_percent` | `double` | Share of data pixels that are valid, as a fraction from 0 to 1. PGC recommends filtering on it over land, with the matchtag density. |
| `pgc:valid_area_sqkm` | `double` | Area in km² of valid data pixels: those the bitmask does not flag as potentially erroneous. |
| `pgc:water_area_percent` | `double` | Share of data pixels flagged as potential water, as a fraction from 0 to 1. |
| `pgc:water_area_sqkm` | `double` | Area in km² of data pixels the bitmask flags as potential water. |
| `proj:bbox` | `list<double>` | Bounding box of the DEM in its own CRS (`proj:code`), in metres. |
| `proj:centroid` | `struct` | Centroid of the DEM footprint, `lat` and `lon` in degrees. |
| `proj:code` | `string` | CRS of the DEM COG, for example EPSG:3413 (ArcticDEM), EPSG:3031 (REMA) or a UTM zone (EarthDEM strips). |
| `proj:epsg` | `int64` | EPSG code of the DEM's CRS, in the older projection-extension form. Set only in the rows whose `proj:code` is null. |
| `proj:geometry` | `geometry` | Footprint of the DEM in its own CRS. |
| `proj:shape` | `list<int64>` | DEM raster size in pixels, rows then columns. |
| `proj:transform` | `list<double>` | Affine transform of the DEM grid in its CRS. |
| `published` | `timestamp with time zone` | When PGC published the item. |
| `start_datetime` | `timestamp with time zone` | Earliest acquisition time of the pair's images, UTC. |
| `title` | `string` | The item title PGC gives, the same as `id`. |
| `year` | `integer` | Hive partition key, from the path: the year of `datetime`. DuckDB adds it with `hive_partitioning = true`. |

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

## Suitable uses

- Measuring elevation change between dates: glacier thinning, permafrost thaw, landslides, volcanoes.
- Choosing the best-quality strips over an area with `pgc:valid_area_matchtag_density` and `pgc:valid_area_percent`, as PGC's guide recommends.
- Fetching only the COGs that cover an area of interest, instead of the whole archive.

## Not suitable for

- Heights above sea level without conversion. All heights are relative to the WGS84 ellipsoid;
  the guide explains the geoid conversion.
- Bare-earth terrain. These are surface models: they include ice, snow, vegetation and buildings
  as the satellite saw them, from all seasons.
- Accurate absolute heights without your own registration. The guide says strips are not registered to altimetry.

## Known limitations

- Absolute horizontal and vertical accuracy have not been verified, PGC's guide says.
- Footprints that cross the antimeridian are split into two polygons, and their `bbox` then spans
  -180 to 180 degrees of longitude.
- Alaska strips acquired from June 2022 on are not public, because of the licence of the source imagery (EOCL).
- In 840 of the 606,436 rows, PGC's item gives `proj:code`, `proj:shape`, `proj:transform` and `proj:bbox` as null. All of them give the CRS in the older `proj:epsg` field instead. Read the grid from the COG itself there.
<!-- 840 rows have all four null:
SELECT count(*) FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s041-2m/index/year=*/items.parquet', hive_partitioning = false) HAVING count(*) FILTER (WHERE "proj:code" IS NULL AND "proj:shape" IS NULL AND "proj:transform" IS NULL AND "proj:bbox" IS NULL) <> 840
-->

- 1 asset href in PGC's items name a file the bucket does not hold (HTTP 404). They keep the publisher's href and have no `file:size`:
  - <https://pgc-opendata-dems.s3.us-west-2.amazonaws.com/arcticdem/strips/s2s041/2m/n68w034/SETSM_s2s041_WV02_20230920_10300100ED6FBF00_10300100EE0F3700_2m_seg1_dem_10m_shade_masked.tif>

## Provenance

`tools/list_bucket.py` listed PGC's bucket (key, size, ETag). `tools/fetch_items.py` read every
item JSON of PGC's [static STAC](https://pgc-opendata-dems.s3.us-west-2.amazonaws.com/arcticdem/strips/s2s041/2m.json), one geocell or supertile catalog at a time,
and `tools/build_index.py` converted them with
[stac-geoparquet](https://github.com/stac-utils/stac-geoparquet), adding `file:size` and
`file:checksum` from the listing. Two other changes: a `null` `proj:geometry` is dropped
(stac-geoparquet cannot encode it), and an asset href written relative to its item JSON (`./<file>`)
is made absolute against the item's `self` link, so it still names PGC's file. The build fails if an
id repeats, if more than 20 asset hrefs are not objects in the bucket, or if the partitions do not
add up to the items read. The newest `published`
date among the items is 2025-04-14. The overview and footprints are built from the
index and PGC's own mosaic VRTs by `tools/make_overview.py` and `tools/build_footprints.py`. The
scripts are in the [source repository](https://github.com/portolan-mirrors/pgc-dems).

## How this catalog stays current

A [daily job](https://github.com/portolan-mirrors/pgc-dems/blob/main/.github/workflows/sync.yml) lists the top level of each product
prefix in PGC's bucket, where the per-cell STAC catalogs sit, and compares their ETags with the
state of the last sync. It rebuilds only the collections whose cells changed, and in them only the
cells that changed, then publishes the new partitions before the metadata. See the
[source repository's README](https://github.com/portolan-mirrors/pgc-dems#how-this-mirror-stays-current).

## Licence, acknowledgement and citation

CC BY 4.0 ([legal code](https://creativecommons.org/licenses/by/4.0/legalcode)), as PGC's STAC and its
[products guide](https://www.pgc.umn.edu/guides/stereo-derived-elevation-models/pgc-dem-products-arcticdem-rema-and-earthdem/) state. PGC's [acknowledgement policy](https://www.pgc.umn.edu/guides/user-services/acknowledgement-policy/) requires an
acknowledgement in any published work. For these DEMs:

> DEMs provided by the Polar Geospatial Center under NSF-OPP awards 1043681, 1559691, 1542736, 1810976, and 2129685.

For any data access through PGC:

> Geospatial support for this work provided by the Polar Geospatial Center under NSF-OPP awards 1043681, 1559691, 2129685, and 2434541.

For figures, the policy asks for: "DEM(s) created by the Polar Geospatial Center from Vantor imagery." Citation:

> Porter, C., Howat, I., Noh, M.J., Husby, E., Khuvis, S., Danish, E., Tomko, K., Gardiner, J., Negrete, A., Yadav, B., Klassen, J., Kelleher, C., Cloutier, M., Bakker, J., Enos, J., Arnold, G., Bauer, G., and Morin, P., 2023, “ArcticDEM – Strips, Version 4.1”, https://doi.org/10.7910/DVN/3VDC4W, Harvard Dataverse, V1, [Date Accessed].

Contact for this catalog: nissim@radiant.earth.
