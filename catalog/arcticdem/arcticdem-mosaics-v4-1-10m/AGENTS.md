# AGENTS.md: ArcticDEM DEM mosaic v4.1, 10m

STAC-GeoParquet index of PGC's `arcticdem-mosaics-v4.1-10m` collection, one row per mosaic tile.
The column semantics shared by every mosaic collection are in the
[project AGENTS.md](../AGENTS.md#mosaics); read it first. Specific to this one:

- Index: `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v4-1-10m/index/tiles.parquet`; over HTTPS,
  `https://data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v4-1-10m/index/tiles.parquet`.
- 2,485 rows, 2007-11-05 to 2021-11-09. Asset keys with an href: `count`, `datamask`, `dem`, `hillshade`, `mad`, `maxdate`, `metadata`, `mindate`.
- The COG CRS is NSIDC Sea Ice Polar Stereographic North (EPSG:3413); transform your point before sampling.


<!-- Every row is a 10m tile of version 4.1:
SELECT id FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v4-1-10m/index/tiles.parquet') WHERE gsd <> 10 OR "pgc:release_version" <> '4.1' LIMIT 1
-->

## Recipes

A regional read: the tiles whose footprints meet a box of 10 by 4 degrees around the point,
and the bytes of their DEMs. The `bbox` covering column prefilters; `ST_Intersects` keeps only
real overlaps (a polar or antimeridian tile's bbox can overlap a box its footprint misses):

```sql
INSTALL httpfs; LOAD httpfs; INSTALL spatial; LOAD spatial;
SET s3_region = 'us-west-2';
SELECT count(*) AS tiles, round(sum(assets.dem."file:size") / 1e9, 2) AS dem_gb
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v4-1-10m/index/tiles.parquet')
WHERE bbox.xmin <= -33.46 AND bbox.xmax >= -43.46 AND bbox.ymin <= 74.58 AND bbox.ymax >= 70.58
  AND ST_Intersects(geometry, ST_MakeEnvelope(-43.46, 70.58, -33.46, 74.58));
```

The tiles that cover a point, with the URL of each DEM COG:

```sql
INSTALL httpfs; LOAD httpfs; INSTALL spatial; LOAD spatial;
SET s3_region = 'us-west-2';
SELECT id, "pgc:num_components" AS dems, assets.dem.href AS dem
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v4-1-10m/index/tiles.parquet')
WHERE ST_Intersects(geometry, ST_Point(-38.46, 72.58));
```
