# AGENTS.md: ArcticDEM DEM strips, version s2s041, 2m

STAC-GeoParquet index of PGC's `arcticdem-strips-s2s041-2m` collection, one row per strip DEM segment.
The column semantics shared by every strip collection are in the
[project AGENTS.md](../AGENTS.md#strips); read it first. Specific to this one:

- Index: `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s041-2m/index/year=*/items.parquet` (add `hive_partitioning = true` for the `year` column); over HTTPS,
  `https://data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s041-2m/index/year=2024/items.parquet` (one year; swap the year).
- 606,436 rows, 2007-11-25 to 2024-12-31. Asset keys with an href: `dem`, `hillshade`, `hillshade_masked`, `mask`, `matchtag`, `metadata`, `readme`.
- The COG CRS is NSIDC Sea Ice Polar Stereographic North (EPSG:3413); transform your point before sampling.
- In 840 of the 606,436 rows, PGC's item gives `proj:code`, `proj:shape`, `proj:transform` and `proj:bbox` as null. All of them give the CRS in the older `proj:epsg` field instead. Read the grid from the COG itself there.
<!-- 840 rows have all four null:
SELECT count(*) FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s041-2m/index/year=*/items.parquet', hive_partitioning = false) HAVING count(*) FILTER (WHERE "proj:code" IS NULL AND "proj:shape" IS NULL AND "proj:transform" IS NULL AND "proj:bbox" IS NULL) <> 840
-->
<!-- 840 of them have a proj:epsg:
SELECT count(*) FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s041-2m/index/year=*/items.parquet', hive_partitioning = false) HAVING count(*) FILTER (WHERE "proj:code" IS NULL AND "proj:shape" IS NULL AND "proj:transform" IS NULL AND "proj:bbox" IS NULL AND "proj:epsg" IS NOT NULL) <> 840
-->

<!-- Every row's year partition matches the year of its datetime:
SELECT id FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s041-2m/index/year=*/items.parquet', hive_partitioning = true) WHERE year <> year(datetime) LIMIT 1
-->
<!-- datetime equals start_datetime in every row:
SELECT id FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s041-2m/index/year=*/items.parquet', hive_partitioning = false) WHERE datetime IS DISTINCT FROM start_datetime LIMIT 1
-->

## Recipes

A time series at one point on Jakobshavn Isbrae (Sermeq Kujalleq), the fastest glacier in Greenland: the five most recent years with strips there, with the count and the best match-point density of each year (drop the `LIMIT` for every year):

```sql
INSTALL httpfs; LOAD httpfs; INSTALL spatial; LOAD spatial;
SET s3_region = 'us-west-2';
SELECT year, count(*) AS strips, max("pgc:valid_area_matchtag_density") AS best_matchtag
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s041-2m/index/year=*/items.parquet', hive_partitioning = true)
WHERE bbox.xmin <= -49.9 AND bbox.xmax >= -49.9 AND bbox.ymin <= 69.17 AND bbox.ymax >= 69.17
  AND ST_Intersects(geometry, ST_Point(-49.9, 69.17))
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
