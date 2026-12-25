# AGENTS.md: REMA DEM strips, version s2s041, 2m

STAC-GeoParquet index of PGC's `rema-strips-s2s041-2m` collection, one row per strip DEM segment.
The column semantics shared by every strip collection are in the
[project AGENTS.md](../AGENTS.md#strips); read it first. Specific to this one:

- Index: `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s041-2m/index/year=*/items.parquet` (add `hive_partitioning = true` for the `year` column); over HTTPS,
  `https://data.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s041-2m/index/year=2025/items.parquet` (one year; swap the year).
- 443,853 rows, 2007-11-27 to 2025-01-01. Asset keys with an href: `dem`, `hillshade`, `hillshade_masked`, `mask`, `matchtag`, `metadata`, `readme`.
- The COG CRS is Antarctic Polar Stereographic (EPSG:3031); transform your point before sampling.
- In 1,256 of the 443,853 rows, PGC's item gives `proj:code`, `proj:shape`, `proj:transform` and `proj:bbox` as null. All of them give the CRS in the older `proj:epsg` field instead. Read the grid from the COG itself there.
<!-- 1,256 rows have all four null:
SELECT count(*) FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s041-2m/index/year=*/items.parquet', hive_partitioning = false) HAVING count(*) FILTER (WHERE "proj:code" IS NULL AND "proj:shape" IS NULL AND "proj:transform" IS NULL AND "proj:bbox" IS NULL) <> 1256
-->
<!-- 1,256 of them have a proj:epsg:
SELECT count(*) FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s041-2m/index/year=*/items.parquet', hive_partitioning = false) HAVING count(*) FILTER (WHERE "proj:code" IS NULL AND "proj:shape" IS NULL AND "proj:transform" IS NULL AND "proj:bbox" IS NULL AND "proj:epsg" IS NOT NULL) <> 1256
-->

<!-- Every row's year partition matches the year of its datetime:
SELECT id FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s041-2m/index/year=*/items.parquet', hive_partitioning = true) WHERE year <> year(datetime) LIMIT 1
-->
<!-- datetime equals start_datetime in every row:
SELECT id FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s041-2m/index/year=*/items.parquet', hive_partitioning = false) WHERE datetime IS DISTINCT FROM start_datetime LIMIT 1
-->

## Recipes

The geocells with the most strips, and the years they span:

```sql
INSTALL httpfs; LOAD httpfs;
SET s3_region = 'us-west-2';
SELECT "pgc:geocell" AS geocell, count(*) AS strips, min(year) AS first, max(year) AS last
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s041-2m/index/year=*/items.parquet', hive_partitioning = true)
GROUP BY geocell ORDER BY strips DESC LIMIT 5;
```

The best strips of 2025 by match-point density, with the URL of each DEM COG and its size:

```sql
INSTALL httpfs; LOAD httpfs;
SELECT id, datetime, "pgc:valid_area_matchtag_density" AS matchtag,
       assets.dem.href AS dem, assets.dem."file:size" AS bytes
FROM read_parquet('https://data.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s041-2m/index/year=2025/items.parquet')
WHERE "pgc:valid_area_percent" > 0.9
ORDER BY matchtag DESC LIMIT 5;
```
