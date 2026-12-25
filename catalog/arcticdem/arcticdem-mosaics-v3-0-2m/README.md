# ArcticDEM DEM mosaic v3.0, 2m

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v3-0-2m/collection.json) · [Source repository](https://github.com/portolan-mirrors/pgc-dems) · [Report a problem](https://github.com/portolan-mirrors/pgc-dems/issues) · [Hosting repository](https://source.coop/portolan-mirrors/pgc-dems)

> Agents and scripts: read [AGENTS.md](AGENTS.md) first. It has the column quirks and
> queries that were run against the published files.

An index of the 9,228 tiles of the ArcticDEM DEM mosaic v3.0 at 2m, one row per tile, as STAC-GeoParquet. A mosaic tile combines many strip DEMs of different dates into one surface (manual selection method). Each row links the files in PGC's public AWS bucket (27,684 files, 17.0 TB); nothing is copied. The index is split into one file. Query it at `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v3-0-2m/index/tiles.parquet`.

## What the data is

Each row is one mosaic tile in NSIDC Sea Ice Polar Stereographic North (EPSG:3413): the DEM in metres above the WGS84
ellipsoid, plus the auxiliary rasters PGC provides for the version. The naming key is
`<tile>_<subtile>_<resolution>_<version>`. Files linked from `assets` (from PGC's guide):
`dem` (32-bit elevation), `browse` or `hillshade` (10 m hillshade), `mad` (median absolute
deviation of the contributing DEMs), `count` (number of contributing DEMs), `mindate` and
`maxdate` (earliest and latest contributing date, in days since 2000-01-01), `datamask` (1 where
heights come purely from SETSM), and `metadata` (`*_meta.txt`). Version 3.0 has only `dem`,
`browse` and `metadata`. Tiles are 50 by 50 km subtiles.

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

The tiles that cover a point, with the URL of each DEM COG:

```sql
INSTALL httpfs; LOAD httpfs; INSTALL spatial; LOAD spatial;
SET s3_region = 'us-west-2';
SELECT id, "pgc:num_components" AS dems, assets.dem.href AS dem
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v3-0-2m/index/tiles.parquet')
WHERE ST_Intersects(geometry, ST_Point(-38.46, 72.58));
```

Open any linked COG with GDAL, rasterio or another COG reader. PGC's bucket allows anonymous
reads, range requests and cross-origin requests from any origin.

## Checksums

Each asset in the index carries `file:size`, from a listing of PGC's bucket. Where S3 holds the
object as a single part, its ETag is the MD5 of the bytes, so the asset also carries that MD5 as
`file:checksum` (multihash prefix `d50110`). Multipart objects have no digest from S3, and PGC's
STAC carries none, so they have only `file:size`: hashing them would mean reading the whole
17.0 TB here. Of the 27,684 linked files, 10,237 carry an MD5
(3 GB).

## Visuals

- **Shaded relief tinted by elevation** (default): The mosaic's overview COG: multidirectional hillshade of the mosaic, tinted by height above the WGS84 ellipsoid from dark blue at sea level through grey to yellow at the highest ground (a cividis-like ramp). Needs maplibre-cog-protocol for cog:// sources.

## Schema

The index follows [stac-geoparquet](https://github.com/stac-utils/stac-geoparquet): one row per
publisher item, with its properties as top-level columns, `assets` as a struct (one field per
asset key) and `links` as a list of structs.
Values are as PGC wrote them, plus `file:size` and `file:checksum` on each asset.

| Column | Type | Description |
|---|---|---|
| `assets` | `struct` | The tile's files, each with `href`, `type`, `roles`, `title`, the alternate `s3` href, `file:size` and, for single-part objects, `file:checksum`: `dem` (elevation COG, float32, nodata -9999), `hillshade` or `browse` (10 m hillshade), `metadata` (`*_meta.txt`), and from v4.1 and REMA v2.0 also `mad`, `count`, `mindate`, `maxdate` and (ArcticDEM v4.1) `datamask`. |
| `bbox` | `struct` | Bounding box of `geometry`, in degrees (`xmin`, `ymin`, `xmax`, `ymax`). It is the GeoParquet covering column, so a filter on it skips row groups. A footprint across the antimeridian has a bbox from -180 to 180. |
| `collection` | `string` | The publisher's collection id, the same as this collection's id. |
| `geometry` | `geometry` | Footprint in OGC:CRS84 longitude and latitude, as PGC wrote it. A footprint across the antimeridian is a MultiPolygon split at 180 degrees. |
| `id` | `string` | The tile id: `<supertile>_<subtile>_<resolution>_v<version>` for 2 m subtiles, `<supertile>_<resolution>_v<version>` for 10 and 32 m tiles. Unique per row. |
| `links` | `list<struct>` | The publisher's links for the item, including `self` (its item JSON in PGC's bucket) and `parent` (the geocell or supertile catalog). |
| `stac_extensions` | `list<string>` | Schema URLs of the extensions the item uses: PGC's projection v2.0.0 and alternate-assets v1.2.0, plus file v2.1.0, added here for `file:size` and `file:checksum`. |
| `stac_version` | `string` | STAC version of the publisher's item. |
| `type` | `string` | STAC object type. `Feature` in every row. |
| `constellation` | `string` | `maxar` in every row: the source imagery is from the Maxar (now Vantor) constellation. |
| `created` | `timestamp with time zone` | The item's `created` time as PGC wrote it. The guide defines the DEM's creation date as the date of scenes2strips processing (strips) or the tile's creation (mosaics). |
| `datetime` | `timestamp with time zone` | Equal to `start_datetime` in PGC's items. |
| `description` | `string` | PGC's one-line description of the product, the same in every row. |
| `end_datetime` | `timestamp with time zone` | Date of the latest strip that contributes to the tile. |
| `gsd` | `int64` | Ground sample distance of the DEM in metres (PGC's `gsd`). Null in many strip items; the resolution is also in the id and the collection id. |
| `license` | `string` | SPDX licence id PGC wrote in each item, `CC-BY-4.0`. |
| `pgc:data_perc` | `double` | Share of pixels in the tile marked as SETSM match points, as a fraction from 0 to 1 (PGC's `data_percent`). |
| `pgc:num_components` | `int64` | Count of unique stereo pairs merged into the tile (PGC's `num_components`). |
| `pgc:pairname_ids` | `list<string>` | The stereo pairs whose strips were merged into the tile. |
| `pgc:release_version` | `string` | Release version of the mosaic dataset, for example `4.1`. |
| `pgc:supertile` | `string` | ID of the 100 by 100 km tile that contains it (PGC's `supertile`). Also the folder in PGC's bucket. |
| `pgc:tile` | `string` | ID of the tile in the project tile grid (PGC's `tile`). |
| `proj:bbox` | `list<double>` | Bounding box of the DEM in its own CRS (`proj:code`), in metres. |
| `proj:centroid` | `struct` | Centroid of the DEM footprint, `lat` and `lon` in degrees. |
| `proj:code` | `string` | CRS of the DEM COG, for example EPSG:3413 (ArcticDEM), EPSG:3031 (REMA) or a UTM zone (EarthDEM strips). |
| `proj:geometry` | `geometry` | Footprint of the DEM in its own CRS. |
| `proj:shape` | `list<int64>` | DEM raster size in pixels, rows then columns. |
| `proj:transform` | `list<double>` | Affine transform of the DEM grid in its CRS. |
| `published` | `timestamp with time zone` | When PGC published the item. |
| `start_datetime` | `timestamp with time zone` | Date of the earliest strip that contributes to the tile. |
| `title` | `string` | The item title PGC gives, the same as `id`. |

## Partitions

| Partition | Rows | First | Last | File |
|---|---:|---|---|---|
| all tiles | 9,228 | 2008-02-15 | 2017-09-10 | [tiles.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v3-0-2m/index/tiles.parquet) (2.7 MB) |

## Suitable uses

- A seamless high-resolution surface for terrain analysis, orthorectification, mapping and visualization.
- Judging per-pixel confidence with the `count` and `mad` rasters (v4.1 and REMA v2.0).
- Fetching only the tiles that cover an area of interest.

## Not suitable for

- Heights above sea level without conversion. All heights are relative to the WGS84 ellipsoid;
  the guide explains the geoid conversion.
- Bare-earth terrain. These are surface models: they include ice, snow, vegetation and buildings
  as the satellite saw them, from all seasons.
- Change detection. In PGC's words: "Mosaics are not intended for temporal research and are most valuable for visualizations and comprehensive coverage."

## Known limitations

- Absolute horizontal and vertical accuracy have not been verified, PGC's guide says.
- Footprints that cross the antimeridian are split into two polygons, and their `bbox` then spans
  -180 to 180 degrees of longitude.
- Alaska strips acquired from June 2022 on are not public, because of the licence of the source imagery (EOCL).



## Provenance

`tools/list_bucket.py` listed PGC's bucket (key, size, ETag). `tools/fetch_items.py` read every
item JSON of PGC's [static STAC](https://pgc-opendata-dems.s3.us-west-2.amazonaws.com/arcticdem/mosaics/v3.0/2m.json), one geocell or supertile catalog at a time,
and `tools/build_index.py` converted them with
[stac-geoparquet](https://github.com/stac-utils/stac-geoparquet), adding `file:size` and
`file:checksum` from the listing. Two other changes: a `null` `proj:geometry` is dropped
(stac-geoparquet cannot encode it), and an asset href written relative to its item JSON (`./<file>`)
is made absolute against the item's `self` link, so it still names PGC's file. The build fails if an
id repeats, if more than 20 asset hrefs are not objects in the bucket, or if the partitions do not
add up to the items read. The newest `published`
date among the items is 2018-09-09. The overview and footprints are built from the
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

PGC's products guide gives no citation for v3.0. Its citation for release v4.1 is below; name v3.0 where you use it:

> Porter, C., Howat, I., Noh, M.J., Husby, E., Khuvis, S., Danish, E., Tomko, K., Gardiner, J., Negrete, A., Yadav, B., Klassen, J., Kelleher, C., Cloutier, M., Bakker, J., Enos, J., Arnold, G., Bauer, G., and Morin, P., 2023, “ArcticDEM – Mosaics, Version 4.1”, https://doi.org/10.7910/DVN/3VDC4W, Harvard Dataverse, V1, [Date Accessed].

Contact for this catalog: nissim@radiant.earth.
