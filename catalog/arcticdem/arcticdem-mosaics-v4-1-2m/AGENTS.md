# AGENTS.md: ArcticDEM DEM mosaic v4.1, 2m

STAC-GeoParquet index of PGC's `arcticdem-mosaics-v4.1-2m` collection, one row per mosaic tile.
The column semantics shared by every mosaic collection are in the
[project AGENTS.md](../AGENTS.md#mosaics); read it first. Specific to this one:

- Index: `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v4-1-2m/index/tiles.parquet`; over HTTPS,
  `https://data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v4-1-2m/index/tiles.parquet`.
- 9,126 rows, 2007-11-05 to 2021-11-09. Asset keys with an href: `count`, `datamask`, `dem`, `hillshade`, `mad`, `maxdate`, `metadata`, `mindate`.
- The COG CRS is NSIDC Sea Ice Polar Stereographic North (EPSG:3413); transform your point before sampling.


<!-- Every row is a 2m tile of version 4.1:
SELECT id FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v4-1-2m/index/tiles.parquet') WHERE gsd <> 2 OR "pgc:release_version" <> '4.1' LIMIT 1
-->

## Recipes

The tiles that cover a point, with the URL of each DEM COG:

```sql
INSTALL httpfs; LOAD httpfs; INSTALL spatial; LOAD spatial;
SET s3_region = 'us-west-2';
SELECT id, "pgc:num_components" AS pairs, assets.dem.href AS dem
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v4-1-2m/index/tiles.parquet')
WHERE ST_Intersects(geometry, ST_Point(-38.46, 72.58));
```

The 2 m subtiles of the supertile at that point, and the size of each DEM, to plan a download:

```sql
INSTALL httpfs; LOAD httpfs; INSTALL spatial; LOAD spatial;
SET s3_region = 'us-west-2';
WITH s AS (SELECT "pgc:supertile" AS st FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v4-1-2m/index/tiles.parquet')
           WHERE ST_Intersects(geometry, ST_Point(-38.46, 72.58)) LIMIT 1)
SELECT id, round(assets.dem."file:size" / 1e9, 2) AS dem_gb
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v4-1-2m/index/tiles.parquet') WHERE "pgc:supertile" = (SELECT st FROM s) ORDER BY id;
```
