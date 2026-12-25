"""Descriptions of the index columns, for table:columns and the README schema tables.

Field meanings are quoted or paraphrased from the Metadata section of PGC's DEM
products guide
(https://www.pgc.umn.edu/guides/stereo-derived-elevation-models/pgc-dem-products-arcticdem-rema-and-earthdem/),
whose short field names map onto the `pgc:` properties of PGC's STAC items. A
field the guide does not define says so. describe_columns() fails on a column
with no description, so a new upstream field cannot slip in undocumented.
"""
from __future__ import annotations

GUIDE = "PGC's guide"

COMMON = {
    "id": None,  # per kind, below
    "bbox": "Bounding box of `geometry`, in degrees (`xmin`, `ymin`, `xmax`, `ymax`). It is the "
            "GeoParquet covering column, so a filter on it skips row groups. A footprint across the "
            "antimeridian has a bbox from -180 to 180.",
    "type": "STAC object type. `Feature` in every row.",
    "links": "The publisher's links for the item, including `self` (its item JSON in PGC's bucket) "
             "and `parent` (the geocell or supertile catalog).",
    "assets": None,  # per kind
    "geometry": "Footprint in OGC:CRS84 longitude and latitude, as PGC wrote it. A footprint across "
                "the antimeridian is a MultiPolygon split at 180 degrees.",
    "collection": "PGC's STAC API collection id. Mosaic ids keep the dot of the version "
                  "(`arcticdem-mosaics-v4.1-2m`), which this catalog's collection ids make a hyphen; "
                  "strip ids are the same in both.",
    "stac_version": "STAC version of the publisher's item.",
    "stac_extensions": "Schema URLs of the extensions the item uses: PGC's projection v2.0.0 and "
                       "alternate-assets v1.2.0, plus file v2.1.0, added here for `file:size` and "
                       "`file:checksum`.",
    "gsd": "Ground sample distance of the DEM in metres (PGC's `gsd`). Null in many strip items; "
           "the resolution is also in the id and the collection id.",
    "title": "The item title PGC gives, the same as `id`.",
    "created": "The item's `created` time as PGC wrote it. The guide defines the DEM's creation "
               "date as the date of scenes2strips processing (strips) or the tile's creation (mosaics).",
    "license": "SPDX licence id PGC wrote in each item, `CC-BY-4.0`.",
    "published": "When PGC published the item.",
    "description": "PGC's one-line description of the product, the same in every row.",
    "constellation": "`maxar` in every row: the source imagery is from the Maxar (now Vantor) "
                     "constellation.",
    "proj:bbox": "Bounding box of the DEM in its own CRS (`proj:code`), in metres.",
    "proj:code": "CRS of the DEM COG, for example EPSG:3413 (ArcticDEM), EPSG:3031 (REMA) or a UTM "
                 "zone (EarthDEM strips).",
    "proj:shape": "DEM raster size in pixels, rows then columns.",
    "proj:epsg": "EPSG code of the DEM's CRS, in the older projection-extension form. PGC's "
                 "items carry it where `proj:code` is null; the README gives the count.",
    "proj:transform": "Affine transform of the DEM grid in its CRS.",
    "proj:centroid": "Centroid of the DEM footprint, `lat` and `lon` in degrees.",
    "proj:geometry": "Footprint of the DEM in its own CRS.",
}

STRIPS = {
    "id": "The strip DEM segment id (PGC's `dem_id`): `SETSM_<version>_<sensor>_<date>_<image 1>_"
          "<image 2>_<resolution>[_lsf]_seg<n>`, with `_lsf` where `pgc:is_lsf` is true. Unique per row.",
    "assets": "The segment's files, each with `href`, `type`, `roles`, `title`, the alternate `s3` "
              "href, `file:size` and, for single-part objects, `file:checksum`: `dem` (elevation "
              "COG, float32, nodata -9999), `mask` (bitmask COG), `matchtag` (match-point COG), "
              "`hillshade` and `hillshade_masked` (10 m hillshade COGs), `metadata` (`*_mdf.txt`) "
              "and `readme`.",
    "datetime": "Equal to `start_datetime`, the earlier image's acquisition, in every row. Sets the "
                "`year` partition. The date in `id` can be a day earlier.",
    "start_datetime": "Earliest acquisition time of the pair's images, UTC.",
    "end_datetime": "Latest acquisition time of the pair's images, UTC.",
    "instruments": "The Vantor sensors that collected image 1 and image 2 (PGC's `sensor1`, "
                   "`sensor2`), for example `WV01`.",
    "pgc:rmse": "Average RMSE in metres from coregistration of all DEM scenes merged into the "
                "segment.",
    "pgc:is_lsf": "Whether the strip was built from SETSM results run through SETSM's Local Surface "
                  "Fitting module.",
    "pgc:geocell": "The 1 by 1 degree cell that contains the strip centroid, named by its south-west "
                   "corner (for example `n72e129`). Also the folder in PGC's bucket.",
    "pgc:pairname": "Identifier for the stereo pair: `<sensor>_<date>_<image 1>_<image 2>`. A pair "
                    "sensor code like `W1W2` is a cross-track pair.",
    "pgc:image_ids": "Vantor catalog ids of image 1 and image 2 (PGC's `catalogid1`, `catalogid2`).",
    "pgc:is_xtrack": "Whether the pair is cross-track imagery (otherwise in-track).",
    "pgc:stripdemid": "Identifier for the stereo pair built with the given SETSM version and "
                      "resolution.",
    "pgc:s2s_version": "scenes2strips version used to process the strip DEM.",
    "pgc:avg_sun_elevs": "Average sun elevation in degrees of image 1 and of image 2, over the scenes "
                         "merged into the segment.",
    "pgc:setsm_version": "SETSM version used to build the scene DEMs.",
    "pgc:cloud_area_sqkm": "Area in km\u00b2 of data pixels the bitmask flags as potential cloud.",
    "pgc:valid_area_sqkm": "Area in km\u00b2 of valid data pixels: those the bitmask does not flag as "
                           "potentially erroneous.",
    "pgc:water_area_sqkm": "Area in km\u00b2 of data pixels the bitmask flags as potential water.",
    "pgc:cloud_area_percent": "Share of data pixels flagged as potential cloud, as a fraction from 0 "
                              "to 1 (the guide calls it a percent).",
    "pgc:valid_area_percent": "Share of data pixels that are valid, as a fraction from 0 to 1. PGC "
                              "recommends filtering on it over land, with the matchtag density.",
    "pgc:water_area_percent": "Share of data pixels flagged as potential water, as a fraction from 0 "
                              "to 1.",
    "pgc:avg_convergence_angle": "Average convergence angle in degrees of the stereo pairs merged into "
                                 "the segment.",
    "pgc:masked_matchtag_density": "Match-point density of the DEM after masking. The guide does not "
                                   "define this field; compare `pgc:valid_area_matchtag_density`.",
    "pgc:valid_area_matchtag_density": "Share of valid data pixels marked as SETSM match points (PGC's "
                                       "\"ratio\"). A few rows exceed 1. PGC recommends filtering "
                                       "for high values for the best strips.",
    "pgc:avg_expected_height_accuracy": "Average expected height accuracy in metres of the stereo "
                                        "pairs merged into the segment.",
}

MOSAICS = {
    "id": "The tile id: `<supertile>_<subtile>_<resolution>_v<version>` for 2 m subtiles, "
          "`<supertile>_<resolution>_v<version>` for 10 and 32 m tiles. Unique per row.",
    "assets": "The tile's files, each with `href`, `type`, `roles`, `title`, the alternate `s3` href, "
              "`file:size` and, for single-part objects, `file:checksum`: `dem` (elevation COG, "
              "float32, nodata -9999), `hillshade` or `browse` (10 m hillshade), `metadata` "
              "(`*_meta.txt`), and from v4.1 and REMA v2.0 also `mad`, `count`, `mindate`, "
              "`maxdate` and (ArcticDEM v4.1) `datamask`.",
    "datetime": "Equal to `start_datetime` in PGC's items.",
    "start_datetime": "Date of the earliest strip that contributes to the tile.",
    "end_datetime": "Date of the latest strip that contributes to the tile.",
    "pgc:tile": "ID of the tile in the project tile grid (PGC's `tile`).",
    "pgc:supertile": "ID of the 100 by 100 km tile that contains it (PGC's `supertile`). Also the "
                     "folder in PGC's bucket.",
    "pgc:data_perc": "Share of pixels in the tile marked as SETSM match points, as a fraction from 0 "
                     "to 1 (PGC's `data_percent`).",
    "pgc:pairname_ids": "The stereo pairs whose strips were merged into the tile.",
    "pgc:num_components": "Count of unique stereo pairs merged into the tile (PGC's `num_components`).",
    "pgc:release_version": "Release version of the mosaic dataset, for example `4.1`.",
}


def describe_columns(c: dict, schema: list) -> list[dict]:
    """table:columns for one collection, from its measured [name, type] schema."""
    own = STRIPS if c["kind"] == "strips" else MOSAICS
    out = []
    for name, typ in schema:
        desc = own.get(name) or COMMON.get(name)
        if not desc:
            raise SystemExit(f"{c['id']}: column {name!r} has no description in tools/columns.py")
        out.append({"name": name, "type": typ, "description": desc})
    return out
