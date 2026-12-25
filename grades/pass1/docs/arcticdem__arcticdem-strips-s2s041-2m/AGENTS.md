# AGENTS.md: ArcticDEM DEM strips, version s2s041, 2m

STAC-GeoParquet index of PGC's `arcticdem-strips-s2s041-2m` collection: one row per strip DEM segment,
the publisher's STAC item with `file:size` and `file:checksum` added to each asset. The DEMs are
not copied: read the hrefs in `assets` and open the COGs in PGC's bucket (`s3://pgc-opendata-dems`,
us-west-2, anonymous, CORS open).

## Read the index

- All rows: `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s041-2m/index/year=*/items.parquet` with `hive_partitioning = true` for the `year` column.
- Over HTTPS: `https://data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s041-2m/index/year=2024/items.parquet` (one year; swap the year).
- In DuckDB, `SET s3_region = 'us-west-2'` before reading the s3 glob. No credentials are needed.

## Columns that matter

- `assets.dem.href` is the DEM COG. `assets.dem."file:size"` is its size in bytes.
  `assets.<key>."file:checksum"` is an MD5 multihash (`d50110` + hex) and is present only for
  files S3 stored as one part (multipart objects have no MD5 to take); README.md gives the share.
- `geometry` is the footprint in OGC:CRS84. `bbox` is a struct (`xmin`, `ymin`, `xmax`, `ymax`);
  filter on it to skip row groups. Antimeridian footprints are MultiPolygons with a full-width bbox.
- `pgc:geocell` names the PGC folder the item sits in (1 by 1 degree geocell of the strip centroid, named by its south-west corner).
- `datetime` equals `start_datetime`, the earlier image's acquisition (`end_datetime` is the later one's); the date in `id` can be a day earlier. `pgc:valid_area_matchtag_density` and `pgc:valid_area_percent` are the quality fields PGC recommends filtering on (over land-water edges, use only the matchtag density).
- Heights are metres above the WGS84 ellipsoid, not sea level.

<!-- Every row's year partition matches the year of its datetime:
SELECT id FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s041-2m/index/year=*/items.parquet', hive_partitioning = true) WHERE year <> year(datetime) LIMIT 1
-->
<!-- datetime equals start_datetime in every row:
SELECT id FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s041-2m/index/year=*/items.parquet', hive_partitioning = false) WHERE datetime IS DISTINCT FROM start_datetime LIMIT 1
-->

## Recipes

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

## Gotchas

- The COG CRS is NSIDC Sea Ice Polar Stereographic North (EPSG:3413); transform your point before sampling.
- `proj:*` columns describe the DEM grid in that CRS. In 840 of the 606,436 rows, PGC's item gives `proj:code`, `proj:shape`, `proj:transform` and `proj:bbox` as null. All of them give the CRS in the older `proj:epsg` field instead. Read the grid from the COG itself there.
<!-- 840 rows have all four null:
SELECT count(*) FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s041-2m/index/year=*/items.parquet', hive_partitioning = false) HAVING count(*) FILTER (WHERE "proj:code" IS NULL AND "proj:shape" IS NULL AND "proj:transform" IS NULL AND "proj:bbox" IS NULL) <> 840
-->
- Do not walk PGC's static STAC or list the bucket to find files: the index holds every item of
  the collection as of the collection's `updated` time.
