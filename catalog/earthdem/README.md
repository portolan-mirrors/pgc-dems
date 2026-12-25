# EarthDEM

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/pgc-dems/earthdem/catalog.json) · [Source repository](https://github.com/portolan-mirrors/pgc-dems) · [Report a problem](https://github.com/portolan-mirrors/pgc-dems/issues) · [Hosting repository](https://source.coop/portolan-mirrors/pgc-dems)

> Agents and scripts: read [AGENTS.md](AGENTS.md) first.

EarthDEM: 2 m strip digital surface models between about 60 degrees north and 60 degrees south, from the Polar Geospatial Center. Only the publicly released strips, around the Great Lakes of North America, are here; PGC restricts the rest to eligible US federal users.

| Collection | Holds | Period | Linked data |
|---|---|---|---|
| [EarthDEM DEM strips, version s2s041, 2m](earthdem-strips-s2s041-2m/README.md) | 4,730 strips | 2008-02-08 to 2021-11-04 | 2.4 TB |

See the [catalog README](../README.md#strips-and-mosaics) for how strips, mosaics, versions and
resolutions relate, and for the licence and how the catalog stays current. The sections below hold
what all EarthDEM collections share; each collection README adds what is its own.

## Uses and limits

### Strips

Suitable for:

- Measuring elevation change between dates: glacier thinning, permafrost thaw, landslides, volcanoes.
- Choosing the best-quality strips over an area with `pgc:valid_area_matchtag_density` and
  `pgc:valid_area_percent`, as PGC's guide recommends.
- Fetching only the COGs that cover an area of interest, instead of the whole archive.

Not suitable for:

- Accurate absolute heights without your own registration. The guide says strips are not
  registered to altimetry.

### Both

- Heights are relative to the WGS84 ellipsoid, not sea level; the guide explains the geoid
  conversion.
- These are surface models, not bare earth: they include ice, snow, vegetation and buildings as
  the satellite saw them, from all seasons.
- Absolute horizontal and vertical accuracy have not been verified, PGC's guide says.
- Footprints that cross the antimeridian are split into two polygons, and their `bbox` then spans
  -180 to 180 degrees of longitude.

## Checksums

Each asset in the indexes carries `file:size`, from a listing of PGC's bucket. Where S3 holds the
object as a single part, its ETag is the MD5 of the bytes, so the asset also carries that MD5 as
`file:checksum` (multihash prefix `d50110`). Multipart objects have no digest from S3, and PGC's
STAC carries none, so they have only `file:size`: hashing them would mean reading every multipart
file. Each collection README gives its share.

## Columns

The indexes follow [stac-geoparquet](https://github.com/stac-utils/stac-geoparquet): one row per
publisher item, with its properties as top-level columns, `assets` as a struct (one field per
asset key) and `links` as a list of structs. Values are as PGC wrote them, plus `file:size` and
`file:checksum` on each asset. The same descriptions are in each collection's `table:columns`.

### Strips

| Column | Type | Description |
|---|---|---|
| `assets` | `struct` | The segment's files, each with `href`, `type`, `roles`, `title`, the alternate `s3` href, `file:size` and, for single-part objects, `file:checksum`: `dem` (elevation COG, float32, nodata -9999), `mask` (bitmask COG), `matchtag` (match-point COG), `hillshade` and `hillshade_masked` (10 m hillshade COGs), `metadata` (`*_mdf.txt`) and `readme`. |
| `bbox` | `struct` | Bounding box of `geometry`, in degrees (`xmin`, `ymin`, `xmax`, `ymax`). It is the GeoParquet covering column, so a filter on it skips row groups. A footprint across the antimeridian has a bbox from -180 to 180. |
| `collection` | `string` | PGC's STAC API collection id. Mosaic ids keep the dot of the version (`arcticdem-mosaics-v4.1-2m`), which this catalog's collection ids make a hyphen; strip ids are the same in both. |
| `geometry` | `geometry` | Footprint in OGC:CRS84 longitude and latitude, as PGC wrote it. A footprint across the antimeridian is a MultiPolygon split at 180 degrees. |
| `id` | `string` | The strip DEM segment id (PGC's `dem_id`): `SETSM_<version>_<sensor>_<date>_<image 1>_<image 2>_<resolution>[_lsf]_seg<n>`, with `_lsf` where `pgc:is_lsf` is true. Unique per row. |
| `links` | `list<struct>` | The publisher's links for the item, including `self` (its item JSON in PGC's bucket) and `parent` (the geocell or supertile catalog). |
| `stac_extensions` | `list<string>` | Schema URLs of the extensions the item uses: PGC's projection v2.0.0 and alternate-assets v1.2.0, plus file v2.1.0, added here for `file:size` and `file:checksum`. |
| `stac_version` | `string` | STAC version of the publisher's item. |
| `type` | `string` | STAC object type. `Feature` in every row. |
| `constellation` | `string` | `maxar` in every row: the source imagery is from the Maxar (now Vantor) constellation. |
| `created` | `timestamp with time zone` | The item's `created` time as PGC wrote it. The guide defines the DEM's creation date as the date of scenes2strips processing (strips) or the tile's creation (mosaics). |
| `datetime` | `timestamp with time zone` | Equal to `start_datetime`, the earlier image's acquisition, in every row. Sets the `year` partition. The date in `id` can be a day earlier. |
| `description` | `string` | PGC's one-line description of the product, the same in every row. |
| `end_datetime` | `timestamp with time zone` | Latest acquisition time of the pair's images, UTC. |
| `gsd` | `int64` | Ground sample distance of the DEM in metres (PGC's `gsd`). Null in many strip items; the resolution is also in the id and the collection id. |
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
| `proj:geometry` | `geometry` | Footprint of the DEM in its own CRS. |
| `proj:shape` | `list<int64>` | DEM raster size in pixels, rows then columns. |
| `proj:transform` | `list<double>` | Affine transform of the DEM grid in its CRS. |
| `published` | `timestamp with time zone` | When PGC published the item. |
| `start_datetime` | `timestamp with time zone` | Earliest acquisition time of the pair's images, UTC. |
| `title` | `string` | The item title PGC gives, the same as `id`. |
| `year` | `integer` | Hive partition key, from the path: the year of `datetime`. DuckDB adds it with `hive_partitioning = true`. |

## Provenance

`tools/list_bucket.py` lists PGC's bucket (key, size, ETag). `tools/fetch_items.py` reads every
item JSON of PGC's static STAC, one geocell or supertile catalog at a time, and
`tools/build_index.py` converts them with
[stac-geoparquet](https://github.com/stac-utils/stac-geoparquet), adding `file:size` and
`file:checksum` from the listing. Two other changes: a `null` `proj:geometry` is dropped
(stac-geoparquet cannot encode it), and an asset href written relative to its item JSON (`./<file>`)
is made absolute against the item's `self` link, so it still names PGC's file. The build fails if
the items read differ from the item JSONs in the listing, if an id repeats, if more than 20 asset
hrefs are not objects in the bucket, or if the partitions do not add up to the items read. The
overviews and footprints are built from the indexes and PGC's own mosaic VRTs by
`tools/make_overview.py` and `tools/build_footprints.py`, in the [source repository](https://github.com/portolan-mirrors/pgc-dems).
