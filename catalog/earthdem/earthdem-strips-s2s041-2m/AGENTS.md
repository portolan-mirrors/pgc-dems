# AGENTS.md: EarthDEM DEM strips, version s2s041, 2m

STAC-GeoParquet index of PGC's `earthdem-strips-s2s041-2m` collection, one row per strip DEM segment.
The column semantics shared by every strip collection are in the
[project AGENTS.md](../AGENTS.md#strips); read it first. Specific to this one:

- Index: `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/earthdem/earthdem-strips-s2s041-2m/index/year=*/items.parquet` (add `hive_partitioning = true` for the `year` column); over HTTPS,
  `https://data.source.coop/portolan-mirrors/pgc-dems/earthdem/earthdem-strips-s2s041-2m/index/year=2021/items.parquet` (one year; swap the year).
- 4,730 rows, 2008-02-08 to 2021-11-04. Asset keys with an href: `dem`, `hillshade`, `hillshade_masked`, `mask`, `matchtag`, `metadata`, `readme`.
- The COG CRS is the UTM zone of each strip (WGS84); transform your point before sampling.


<!-- Every row's year partition matches the year of its datetime:
SELECT id FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/earthdem/earthdem-strips-s2s041-2m/index/year=*/items.parquet', hive_partitioning = true) WHERE year <> year(datetime) LIMIT 1
-->
<!-- datetime equals start_datetime in every row:
SELECT id FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/earthdem/earthdem-strips-s2s041-2m/index/year=*/items.parquet', hive_partitioning = false) WHERE datetime IS DISTINCT FROM start_datetime LIMIT 1
-->

## Recipes

Strips per UTM zone (`proj:code`), the CRS each COG is in:

```sql
INSTALL httpfs; LOAD httpfs;
SET s3_region = 'us-west-2';
SELECT "proj:code" AS crs, count(*) AS strips, round(sum(assets.dem."file:size") / 1e9, 1) AS dem_gb
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/earthdem/earthdem-strips-s2s041-2m/index/year=*/items.parquet', hive_partitioning = false)
GROUP BY crs ORDER BY strips DESC;
```

The best strips of 2021 by match-point density, with the URL of each DEM COG and its size:

```sql
INSTALL httpfs; LOAD httpfs;
SELECT id, datetime, "pgc:valid_area_matchtag_density" AS matchtag,
       assets.dem.href AS dem, assets.dem."file:size" AS bytes
FROM read_parquet('https://data.source.coop/portolan-mirrors/pgc-dems/earthdem/earthdem-strips-s2s041-2m/index/year=2021/items.parquet')
WHERE "pgc:valid_area_percent" > 0.9
ORDER BY matchtag DESC LIMIT 5;
```
