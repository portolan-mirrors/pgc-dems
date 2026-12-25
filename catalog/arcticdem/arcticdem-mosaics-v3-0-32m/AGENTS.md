# AGENTS.md: ArcticDEM DEM mosaic v3.0, 32m

STAC-GeoParquet index of PGC's `arcticdem-mosaics-v3.0-32m` collection: one row per mosaic tile,
the publisher's STAC item with `file:size` and `file:checksum` added to each asset. The DEMs are
not copied: read the hrefs in `assets` and open the COGs in PGC's bucket (`s3://pgc-opendata-dems`,
us-west-2, anonymous, CORS open).

## Read the index

- All rows: `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v3-0-32m/index/tiles.parquet`.
- Over HTTPS: `https://data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v3-0-32m/index/tiles.parquet`.
- In DuckDB, `SET s3_region = 'us-west-2'` before reading the s3 glob. No credentials are needed.

## Columns that matter

- `assets.dem.href` is the DEM COG. `assets.dem."file:size"` is its size in bytes.
  `assets.<key>."file:checksum"` is an MD5 multihash (`d50110` + hex) and is present only for
  files S3 stored as one part (multipart objects have no MD5 to take); README.md gives the share.
- `geometry` is the footprint in OGC:CRS84. `bbox` is a struct (`xmin`, `ymin`, `xmax`, `ymax`);
  filter on it to skip row groups. Antimeridian footprints are MultiPolygons with a full-width bbox.
- `pgc:supertile` names the PGC folder the item sits in (100 by 100 km supertile).
- `start_datetime` and `end_datetime` bound the dates of the contributing strips; `pgc:num_components` counts them.
- Heights are metres above the WGS84 ellipsoid, not sea level.

<!-- Every row is a 32m tile of version 3.0:
SELECT id FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v3-0-32m/index/tiles.parquet') WHERE gsd <> 32 OR "pgc:release_version" <> '3.0' LIMIT 1
-->

## Recipes

The tiles that cover a point, with the URL of each DEM COG:

```sql
INSTALL httpfs; LOAD httpfs; INSTALL spatial; LOAD spatial;
SET s3_region = 'us-west-2';
SELECT id, "pgc:num_components" AS dems, assets.dem.href AS dem
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v3-0-32m/index/tiles.parquet')
WHERE ST_Intersects(geometry, ST_Point(-38.46, 72.58));
```

## Gotchas

- The COG CRS is NSIDC Sea Ice Polar Stereographic North (EPSG:3413); transform your point before sampling.
- `proj:*` columns describe the DEM grid in that CRS. 
- Do not walk PGC's static STAC or list the bucket to find files: the index holds every item of
  the collection as of the collection's `updated` time.
