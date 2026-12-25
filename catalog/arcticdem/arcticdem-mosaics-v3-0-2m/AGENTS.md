# AGENTS.md: ArcticDEM DEM mosaic v3.0, 2m

STAC-GeoParquet index of PGC's `arcticdem-mosaics-v3.0-2m` collection, one row per mosaic tile.
The column semantics shared by every mosaic collection are in the
[project AGENTS.md](../AGENTS.md#mosaics); read it first. Specific to this one:

- Index: `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v3-0-2m/index/tiles.parquet`; over HTTPS,
  `https://data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v3-0-2m/index/tiles.parquet`.
- 9,228 rows, 2008-02-15 to 2017-09-10. Asset keys with an href: `browse`, `dem`, `metadata`.
- The COG CRS is NSIDC Sea Ice Polar Stereographic North (EPSG:3413); transform your point before sampling.


<!-- Every row is a 2m tile of version 3.0:
SELECT id FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v3-0-2m/index/tiles.parquet') WHERE gsd <> 2 OR "pgc:release_version" <> '3.0' LIMIT 1
-->

## Recipes

v3.0 beside v4.1 for the supertiles around a point: how many unique stereo pairs each version merged into each subtile (a join on `pgc:tile` across the two mosaic versions):

```sql
INSTALL httpfs; LOAD httpfs; INSTALL spatial; LOAD spatial;
SET s3_region = 'us-west-2';
WITH old AS (SELECT "pgc:supertile" AS st, "pgc:tile" AS tile, "pgc:num_components" AS v30
                  FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v3-0-2m/index/tiles.parquet') WHERE ST_DWithin(geometry, ST_Point(-38.46, 72.58), 1)),
     new AS (SELECT "pgc:tile" AS tile, "pgc:num_components" AS v41 FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v4-1-2m/index/tiles.parquet'))
SELECT st, tile, v30 AS v30_pairs, v41 AS v41_pairs FROM old LEFT JOIN new USING (tile) ORDER BY tile LIMIT 8;
```
