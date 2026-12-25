# AGENTS.md: ArcticDEM DEM mosaic v3.0, 32m

STAC-GeoParquet index of PGC's `arcticdem-mosaics-v3.0-32m` collection, one row per mosaic tile.
The column semantics shared by every mosaic collection are in the
[project AGENTS.md](../AGENTS.md#mosaics); read it first. Specific to this one:

- Index: `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v3-0-32m/index/tiles.parquet`; over HTTPS,
  `https://data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v3-0-32m/index/tiles.parquet`.
- 2,488 rows, 2008-02-15 to 2017-09-10. Asset keys with an href: `dem`, `metadata`.
- The COG CRS is NSIDC Sea Ice Polar Stereographic North (EPSG:3413); transform your point before sampling.


<!-- Every row is a 32m tile of version 3.0:
SELECT id FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v3-0-32m/index/tiles.parquet') WHERE gsd <> 32 OR "pgc:release_version" <> '3.0' LIMIT 1
-->

## Recipes

The strips behind one tile: unnest the tile's `pgc:pairname_ids` and find each pair's s2s041 strip segments (a join from a mosaic to the strips):

```sql
INSTALL httpfs; LOAD httpfs; INSTALL spatial; LOAD spatial;
SET s3_region = 'us-west-2';
WITH t AS (SELECT unnest("pgc:pairname_ids") AS pair FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v3-0-32m/index/tiles.parquet')
           WHERE ST_Intersects(geometry, ST_Point(-38.46, 72.58)))
SELECT s.id, s.datetime, s.assets.dem.href AS dem
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s041-2m/index/year=*/items.parquet', hive_partitioning = false) s
JOIN t ON s."pgc:pairname" = t.pair
ORDER BY s.datetime DESC LIMIT 5;
```
