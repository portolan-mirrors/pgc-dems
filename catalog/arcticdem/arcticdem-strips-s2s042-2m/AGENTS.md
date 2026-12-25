# AGENTS.md: ArcticDEM DEM strips, version s2s042, 2m

STAC-GeoParquet index of PGC's `arcticdem-strips-s2s042-2m` collection, one row per strip DEM segment.
The column semantics shared by every strip collection are in the
[project AGENTS.md](../AGENTS.md#strips); read it first. Specific to this one:

- Index: `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s042-2m/index/year=*/items.parquet` (add `hive_partitioning = true` for the `year` column); over HTTPS,
  `https://data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s042-2m/index/year=2025/items.parquet` (one year; swap the year).
- 26,350 rows, 2008-07-19 to 2025-11-24. Asset keys with an href: `dem`, `hillshade`, `hillshade_masked`, `mask`, `matchtag`, `metadata`, `readme`.
- The COG CRS is NSIDC Sea Ice Polar Stereographic North (EPSG:3413); transform your point before sampling.
- In every row, PGC's item gives `proj:code`, `proj:shape`, `proj:transform` and `proj:bbox` as null. Read the grid from the COG itself there.
<!-- 26,350 rows have all four null:
SELECT count(*) FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s042-2m/index/year=*/items.parquet', hive_partitioning = false) HAVING count(*) FILTER (WHERE "proj:code" IS NULL AND "proj:shape" IS NULL AND "proj:transform" IS NULL AND "proj:bbox" IS NULL) <> 26350
-->

<!-- Every row's year partition matches the year of its datetime:
SELECT id FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s042-2m/index/year=*/items.parquet', hive_partitioning = true) WHERE year <> year(datetime) LIMIT 1
-->
<!-- datetime equals start_datetime in every row:
SELECT id FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s042-2m/index/year=*/items.parquet', hive_partitioning = false) WHERE datetime IS DISTINCT FROM start_datetime LIMIT 1
-->

## Recipes

How this release adds to s2s041, year by year (a join across the two strip collections):

```sql
INSTALL httpfs; LOAD httpfs;
SET s3_region = 'us-west-2';
WITH new AS (SELECT year, count(*) AS s2s042 FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s042-2m/index/year=*/items.parquet', hive_partitioning = true) GROUP BY year),
     old AS (SELECT year, count(*) AS s2s041 FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s041-2m/index/year=*/items.parquet', hive_partitioning = true) GROUP BY year)
SELECT year, coalesce(s2s041, 0) AS s2s041, s2s042
FROM new LEFT JOIN old USING (year) ORDER BY year DESC LIMIT 5;
```

The best strips of 2025 by match-point density, with the URL of each DEM COG and its size:

```sql
INSTALL httpfs; LOAD httpfs;
SELECT id, datetime, "pgc:valid_area_matchtag_density" AS matchtag,
       assets.dem.href AS dem, assets.dem."file:size" AS bytes
FROM read_parquet('https://data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s042-2m/index/year=2025/items.parquet')
WHERE "pgc:valid_area_percent" > 0.9
ORDER BY matchtag DESC LIMIT 5;
```
