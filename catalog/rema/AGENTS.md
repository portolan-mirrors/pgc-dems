# AGENTS.md: REMA

The REMA collections of this catalog. Each one indexes one product of the Polar
Geospatial Center (PGC) as STAC-GeoParquet and links the COGs in PGC's bucket.

| Collection id | Index |
|---|---|
| [`rema-strips-s2s042-2m`](rema-strips-s2s042-2m/AGENTS.md) | `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s042-2m/index/year=*/items.parquet` |
| [`rema-strips-s2s041-2m`](rema-strips-s2s041-2m/AGENTS.md) | `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s041-2m/index/year=*/items.parquet` |
| [`rema-mosaics-v2-0-2m`](rema-mosaics-v2-0-2m/AGENTS.md) | `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/rema/rema-mosaics-v2-0-2m/index/tiles.parquet` |
| [`rema-mosaics-v2-0-10m`](rema-mosaics-v2-0-10m/AGENTS.md) | `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/rema/rema-mosaics-v2-0-10m/index/tiles.parquet` |
| [`rema-mosaics-v2-0-32m`](rema-mosaics-v2-0-32m/AGENTS.md) | `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/rema/rema-mosaics-v2-0-32m/index/tiles.parquet` |

Pick the collection, then read its AGENTS.md. Strips are dated single-pair DEMs for change over
time; mosaics are one seamless surface per version and resolution. Where a project has two strip
releases, they cover different periods: s2s042 adds mostly recent strips and does not replace
s2s041, so query both for a full time series. PGC still serves the older mosaic versions, so they are listed
too.

## Columns that matter

Every index is PGC's STAC items, converted with stac-geoparquet, with `file:size` added to each
asset whose file is in the bucket and `file:checksum` where that file is a single-part object. The DEMs are not copied: open the hrefs in `assets` in PGC's
bucket (`s3://pgc-opendata-dems`, us-west-2, anonymous, CORS open). In DuckDB, `SET s3_region =
'us-west-2'` before reading an s3 glob; no credentials are needed.

- `assets.dem.href` is the DEM COG. `assets.dem."file:size"` is its size in bytes.
  `assets.<key>."file:checksum"` is an MD5 multihash (`d50110` + hex) and is present only for
  files S3 stored as one part (multipart objects have no MD5 to take).
- `geometry` is the footprint in OGC:CRS84. `bbox` is a struct (`xmin`, `ymin`, `xmax`, `ymax`);
  filter on it to skip row groups. Antimeridian footprints are MultiPolygons with a full-width bbox.
- `proj:*` columns describe the DEM grid in the COG's CRS.
- Heights are metres above the WGS84 ellipsoid, not sea level.
- Do not walk PGC's static STAC or list the bucket to find files: an index holds every item of its
  collection as of the last daily sync, which rebuilds any cell PGC changes. A strip year item's
  `updated` is when its partition last changed; a collection's `updated` can be later, when only
  another hosted file such as the overview changed.

### Strips

- `pgc:geocell` names the PGC folder the item sits in (1 by 1 degree geocell of the strip centroid,
  named by its south-west corner).
- `datetime` equals `start_datetime`, the earlier image's acquisition (`end_datetime` is the later one's); the date in `id` can be a day earlier. `pgc:valid_area_matchtag_density` and `pgc:valid_area_percent` are the quality fields PGC recommends filtering on (over land-water edges, use only the matchtag density).

### Mosaics

- `pgc:supertile` names the PGC folder the item sits in (100 by 100 km supertile).
- `start_datetime` and `end_datetime` bound the dates of the contributing strips; `pgc:num_components` counts their unique stereo pairs.
