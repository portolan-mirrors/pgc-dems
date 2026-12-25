# ArcticDEM

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/pgc-dems/arcticdem/catalog.json) · [Source repository](https://github.com/portolan-mirrors/pgc-dems) · [Report a problem](https://github.com/portolan-mirrors/pgc-dems/issues) · [Hosting repository](https://source.coop/portolan-mirrors/pgc-dems)

> Agents and scripts: read [AGENTS.md](AGENTS.md) first.

ArcticDEM: 2 m digital surface models of all land north of 60 degrees north, including Greenland, Alaska (2007 to May 2022) and Kamchatka, from the Polar Geospatial Center. Time-stamped strips, and mosaics at 2, 10 and 32 m.

| Collection | Holds | Period | Linked data |
|---|---|---|---|
| [ArcticDEM DEM strips, version s2s042, 2m](arcticdem-strips-s2s042-2m/README.md) | 26,350 strips | 2008-07-19 to 2025-11-24 | 14.2 TB |
| [ArcticDEM DEM strips, version s2s041, 2m](arcticdem-strips-s2s041-2m/README.md) | 606,436 strips | 2007-11-25 to 2024-12-31 | 276.5 TB |
| [ArcticDEM DEM mosaic v4.1, 2m](arcticdem-mosaics-v4-1-2m/README.md) | 9,126 tiles | 2007-11-05 to 2021-11-09 | 17.7 TB |
| [ArcticDEM DEM mosaic v4.1, 10m](arcticdem-mosaics-v4-1-10m/README.md) | 2,485 tiles | 2007-11-05 to 2021-11-09 | 1.1 TB |
| [ArcticDEM DEM mosaic v4.1, 32m](arcticdem-mosaics-v4-1-32m/README.md) | 2,485 tiles | 2007-11-05 to 2021-11-09 | 128 GB |
| [ArcticDEM DEM mosaic v3.0, 2m](arcticdem-mosaics-v3-0-2m/README.md) | 9,228 tiles | 2008-02-15 to 2017-09-10 | 17.0 TB |
| [ArcticDEM DEM mosaic v3.0, 10m](arcticdem-mosaics-v3-0-10m/README.md) | 2,488 tiles | 2008-02-15 to 2017-09-10 | 807 GB |
| [ArcticDEM DEM mosaic v3.0, 32m](arcticdem-mosaics-v3-0-32m/README.md) | 2,488 tiles | 2008-02-15 to 2017-09-10 | 83 GB |

See the [catalog README](../README.md#strips-and-mosaics) for how strips, mosaics, versions and
resolutions relate, and for the licence and how the catalog stays current. The sections below hold
what all ArcticDEM collections share; each collection README adds what is its own.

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

### Mosaics

Suitable for:

- A seamless high-resolution surface for terrain analysis, orthorectification, mapping and
  visualization.
- Judging per-pixel confidence with the `count` and `mad` rasters, where the version has them.
- Fetching only the tiles that cover an area of interest.

Not suitable for:

- Change detection. In PGC's words: "Mosaics are not intended for temporal research and are most valuable for visualizations and comprehensive coverage."

### Both

- Heights are relative to the WGS84 ellipsoid, not sea level; the guide explains the geoid
  conversion.
- These are surface models, not bare earth: they include ice, snow, vegetation and buildings as
  the satellite saw them, from all seasons.
- Absolute horizontal and vertical accuracy have not been verified, PGC's guide says.
- Footprints that cross the antimeridian are split into two polygons, and their `bbox` then spans
  -180 to 180 degrees of longitude.

## Checksums

Each asset whose file is in PGC's bucket carries `file:size`, from a listing of the bucket (a
collection README lists any asset href that names no object). Where S3 holds the
object as a single part, its ETag is the MD5 of the bytes, so the asset also carries that MD5 as
`file:checksum` (multihash prefix `d50110`). Multipart objects have no digest from S3, and PGC's
STAC carries none, so they have only `file:size`: hashing them would mean reading every multipart
file. Each collection README gives its share.

## Columns

The indexes follow [stac-geoparquet](https://github.com/stac-utils/stac-geoparquet): one row per
publisher item, with its properties as top-level columns, `assets` as a struct (one field per
asset key) and `links` as a list of structs. Values are as PGC wrote them, plus `file:size` on each
asset whose file is in the bucket and `file:checksum` where that file is a single-part object. The same descriptions are in each collection's `table:columns`.

### Strips

| Column | Description |
|---|---|
| `assets` | The item's files, each with `href`, `type`, `roles`, `title`, the alternate `s3` href, and, where the file is in PGC's bucket, `file:size` and (single-part objects only) `file:checksum`. Which asset keys a row has depends on the release and resolution: each collection README lists its own, with a count where only some rows have one. |
| `bbox` | Bounding box of `geometry`, in degrees (`xmin`, `ymin`, `xmax`, `ymax`). It is the GeoParquet covering column, so a filter on it skips row groups. A footprint across the antimeridian has a bbox from -180 to 180. |
| `collection` | PGC's STAC API collection id. Mosaic ids keep the dot of the version (`arcticdem-mosaics-v4.1-2m`), which this catalog's collection ids make a hyphen; strip ids are the same in both. |
| `constellation` | `maxar` in every row: the source imagery is from the Maxar (now Vantor) constellation. |
| `created` | The item's `created` time as PGC wrote it. The guide defines the DEM's creation date as the date of scenes2strips processing (strips) or the tile's creation (mosaics). |
| `datetime` | Equal to `start_datetime`, the earlier image's acquisition, in every row. Sets the `year` partition. The date in `id` can be a day earlier. |
| `description` | PGC's one-line description of the product, the same in every row. |
| `end_datetime` | Latest acquisition time of the pair's images, UTC. |
| `geometry` | Footprint in OGC:CRS84 longitude and latitude, as PGC wrote it. A footprint across the antimeridian is a MultiPolygon split at 180 degrees. |
| `gsd` | Ground sample distance of the DEM in metres (PGC's `gsd`). Null in many strip items; the resolution is also in the id and the collection id. |
| `id` | The strip DEM segment id (PGC's `dem_id`): `SETSM_<version>_<sensor>_<date>_<image 1>_<image 2>_<resolution>[_lsf]_seg<n>`, with `_lsf` where `pgc:is_lsf` is true. Unique per row. |
| `instruments` | The Vantor sensors that collected image 1 and image 2 (PGC's `sensor1`, `sensor2`), for example `WV01`. |
| `license` | SPDX licence id PGC wrote in each item, `CC-BY-4.0`. |
| `links` | The publisher's links for the item, including `self` (its item JSON in PGC's bucket) and `parent` (the geocell or supertile catalog). |
| `pgc:avg_convergence_angle` | Average convergence angle in degrees of the stereo pairs merged into the segment. |
| `pgc:avg_expected_height_accuracy` | Average expected height accuracy in metres of the stereo pairs merged into the segment. |
| `pgc:avg_sun_elevs` | Average sun elevation in degrees of image 1 and of image 2, over the scenes merged into the segment. |
| `pgc:cloud_area_percent` | Share of data pixels flagged as potential cloud, as a fraction from 0 to 1 (the guide calls it a percent). |
| `pgc:cloud_area_sqkm` | Area in km² of data pixels the bitmask flags as potential cloud. |
| `pgc:geocell` | The 1 by 1 degree cell that contains the strip centroid, named by its south-west corner (for example `n72e129`). Also the folder in PGC's bucket. |
| `pgc:image_ids` | Vantor catalog ids of image 1 and image 2 (PGC's `catalogid1`, `catalogid2`). |
| `pgc:is_lsf` | Whether the strip was built from SETSM results run through SETSM's Local Surface Fitting module. |
| `pgc:is_xtrack` | Whether the pair is cross-track imagery (otherwise in-track). |
| `pgc:masked_matchtag_density` | Match-point density of the DEM after masking. The guide does not define this field; compare `pgc:valid_area_matchtag_density`. |
| `pgc:pairname` | Identifier for the stereo pair: `<sensor>_<date>_<image 1>_<image 2>`. A pair sensor code like `W1W2` is a cross-track pair. |
| `pgc:rmse` | Average RMSE in metres from coregistration of all DEM scenes merged into the segment. |
| `pgc:s2s_version` | scenes2strips version used to process the strip DEM. |
| `pgc:setsm_version` | SETSM version used to build the scene DEMs. |
| `pgc:stripdemid` | Identifier for the stereo pair built with the given SETSM version and resolution. |
| `pgc:valid_area_matchtag_density` | Share of valid data pixels marked as SETSM match points (PGC's "ratio"). A few rows exceed 1. PGC recommends filtering for high values for the best strips. |
| `pgc:valid_area_percent` | Share of data pixels that are valid, as a fraction from 0 to 1. PGC recommends filtering on it over land, with the matchtag density. |
| `pgc:valid_area_sqkm` | Area in km² of valid data pixels: those the bitmask does not flag as potentially erroneous. |
| `pgc:water_area_percent` | Share of data pixels flagged as potential water, as a fraction from 0 to 1. |
| `pgc:water_area_sqkm` | Area in km² of data pixels the bitmask flags as potential water. |
| `proj:bbox` | Bounding box of the DEM in its own CRS (`proj:code`), in metres. |
| `proj:centroid` | Centroid of the DEM footprint, `lat` and `lon` in degrees. |
| `proj:code` | CRS of the DEM COG, for example EPSG:3413 (ArcticDEM), EPSG:3031 (REMA) or a UTM zone (EarthDEM strips). |
| `proj:epsg` | EPSG code of the DEM's CRS, in the older projection-extension form. PGC's items carry it where `proj:code` is null; the README gives the count. |
| `proj:geometry` | Footprint of the DEM in its own CRS. |
| `proj:shape` | DEM raster size in pixels, rows then columns. |
| `proj:transform` | Affine transform of the DEM grid in its CRS. |
| `published` | When PGC published the item. |
| `stac_extensions` | Schema URLs of the extensions the item uses: PGC's projection v2.0.0 and alternate-assets v1.2.0, plus file v2.1.0, added here for `file:size` and `file:checksum`. |
| `stac_version` | STAC version of the publisher's item. |
| `start_datetime` | Earliest acquisition time of the pair's images, UTC. |
| `title` | The item title PGC gives, the same as `id`. |
| `type` | STAC object type. `Feature` in every row. |
| `year` | Hive partition key, from the path: the year of `datetime`. DuckDB adds it with `hive_partitioning = true`. |

### Mosaics

| Column | Description |
|---|---|
| `assets` | The item's files, each with `href`, `type`, `roles`, `title`, the alternate `s3` href, and, where the file is in PGC's bucket, `file:size` and (single-part objects only) `file:checksum`. Which asset keys a row has depends on the release and resolution: each collection README lists its own, with a count where only some rows have one. |
| `bbox` | Bounding box of `geometry`, in degrees (`xmin`, `ymin`, `xmax`, `ymax`). It is the GeoParquet covering column, so a filter on it skips row groups. A footprint across the antimeridian has a bbox from -180 to 180. |
| `collection` | PGC's STAC API collection id. Mosaic ids keep the dot of the version (`arcticdem-mosaics-v4.1-2m`), which this catalog's collection ids make a hyphen; strip ids are the same in both. |
| `constellation` | `maxar` in every row: the source imagery is from the Maxar (now Vantor) constellation. |
| `created` | The item's `created` time as PGC wrote it. The guide defines the DEM's creation date as the date of scenes2strips processing (strips) or the tile's creation (mosaics). |
| `datetime` | Equal to `start_datetime` in PGC's items. |
| `description` | PGC's one-line description of the product, the same in every row. |
| `end_datetime` | Date of the latest strip that contributes to the tile. |
| `geometry` | Footprint in OGC:CRS84 longitude and latitude, as PGC wrote it. A footprint across the antimeridian is a MultiPolygon split at 180 degrees. |
| `gsd` | Ground sample distance of the DEM in metres (PGC's `gsd`). Null in many strip items; the resolution is also in the id and the collection id. |
| `id` | The tile id: `<supertile>_<subtile>_<resolution>_v<version>` for 2 m subtiles, `<supertile>_<resolution>_v<version>` for 10 and 32 m tiles. Unique per row. |
| `license` | SPDX licence id PGC wrote in each item, `CC-BY-4.0`. |
| `links` | The publisher's links for the item, including `self` (its item JSON in PGC's bucket) and `parent` (the geocell or supertile catalog). |
| `pgc:data_perc` | Share of pixels in the tile marked as SETSM match points, as a fraction from 0 to 1 (PGC's `data_percent`). |
| `pgc:num_components` | Count of unique stereo pairs merged into the tile (PGC's `num_components`). |
| `pgc:pairname_ids` | The stereo pairs whose strips were merged into the tile. |
| `pgc:release_version` | Release version of the mosaic dataset, for example `4.1`. |
| `pgc:supertile` | ID of the 100 by 100 km tile that contains it (PGC's `supertile`). Also the folder in PGC's bucket. |
| `pgc:tile` | ID of the tile in the project tile grid (PGC's `tile`). |
| `proj:bbox` | Bounding box of the DEM in its own CRS (`proj:code`), in metres. |
| `proj:centroid` | Centroid of the DEM footprint, `lat` and `lon` in degrees. |
| `proj:code` | CRS of the DEM COG, for example EPSG:3413 (ArcticDEM), EPSG:3031 (REMA) or a UTM zone (EarthDEM strips). |
| `proj:geometry` | Footprint of the DEM in its own CRS. |
| `proj:shape` | DEM raster size in pixels, rows then columns. |
| `proj:transform` | Affine transform of the DEM grid in its CRS. |
| `published` | When PGC published the item. |
| `stac_extensions` | Schema URLs of the extensions the item uses: PGC's projection v2.0.0 and alternate-assets v1.2.0, plus file v2.1.0, added here for `file:size` and `file:checksum`. |
| `stac_version` | STAC version of the publisher's item. |
| `start_datetime` | Date of the earliest strip that contributes to the tile. |
| `title` | The item title PGC gives, the same as `id`. |
| `type` | STAC object type. `Feature` in every row. |

## Licence and citation

CC BY 4.0 ([legal code](https://creativecommons.org/licenses/by/4.0/legalcode)), as PGC's STAC and its [products guide](https://www.pgc.umn.edu/guides/stereo-derived-elevation-models/pgc-dem-products-arcticdem-rema-and-earthdem/) state. PGC's [acknowledgement policy](https://www.pgc.umn.edu/guides/user-services/acknowledgement-policy/) requires an acknowledgement in any published work. For these DEMs:

> DEMs provided by the Polar Geospatial Center under NSF-OPP awards 1043681, 1559691, 1542736, 1810976, and 2129685.

For any data access through PGC:

> Geospatial support for this work provided by the Polar Geospatial Center under NSF-OPP awards 1043681, 1559691, 2129685, and 2434541.

For figures, the policy asks for: "DEM(s) created by the Polar Geospatial Center from Vantor imagery."

### Citation: strips s2s042

PGC's products guide gives no citation for s2s042. Its citation for release s2s041 is below; name s2s042 where you use it:

> Porter, C., Howat, I., Noh, M.J., Husby, E., Khuvis, S., Danish, E., Tomko, K., Gardiner, J., Negrete, A., Yadav, B., Klassen, J., Kelleher, C., Cloutier, M., Bakker, J., Enos, J., Arnold, G., Bauer, G., and Morin, P., 2023, “ArcticDEM – Strips, Version 4.1”, https://doi.org/10.7910/DVN/3VDC4W, Harvard Dataverse, V1, [Date Accessed].

### Citation: strips s2s041

> Porter, C., Howat, I., Noh, M.J., Husby, E., Khuvis, S., Danish, E., Tomko, K., Gardiner, J., Negrete, A., Yadav, B., Klassen, J., Kelleher, C., Cloutier, M., Bakker, J., Enos, J., Arnold, G., Bauer, G., and Morin, P., 2023, “ArcticDEM – Strips, Version 4.1”, https://doi.org/10.7910/DVN/3VDC4W, Harvard Dataverse, V1, [Date Accessed].

### Citation: mosaics v4.1

> Porter, C., Howat, I., Noh, M.J., Husby, E., Khuvis, S., Danish, E., Tomko, K., Gardiner, J., Negrete, A., Yadav, B., Klassen, J., Kelleher, C., Cloutier, M., Bakker, J., Enos, J., Arnold, G., Bauer, G., and Morin, P., 2023, “ArcticDEM – Mosaics, Version 4.1”, https://doi.org/10.7910/DVN/3VDC4W, Harvard Dataverse, V1, [Date Accessed].

### Citation: mosaics v3.0

PGC's products guide gives no citation for v3.0. Its citation for release v4.1 is below; name v3.0 where you use it:

> Porter, C., Howat, I., Noh, M.J., Husby, E., Khuvis, S., Danish, E., Tomko, K., Gardiner, J., Negrete, A., Yadav, B., Klassen, J., Kelleher, C., Cloutier, M., Bakker, J., Enos, J., Arnold, G., Bauer, G., and Morin, P., 2023, “ArcticDEM – Mosaics, Version 4.1”, https://doi.org/10.7910/DVN/3VDC4W, Harvard Dataverse, V1, [Date Accessed].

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
