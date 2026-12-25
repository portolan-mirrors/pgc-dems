# AGENTS.md: REMA DEM mosaic v2.0, 10m

STAC-GeoParquet index of PGC's `rema-mosaics-v2.0-10m` collection, one row per mosaic tile.
The column semantics shared by every mosaic collection are in the
[project AGENTS.md](../AGENTS.md#mosaics); read it first. Specific to this one:

- Index: `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/rema/rema-mosaics-v2-0-10m/index/tiles.parquet`; over HTTPS,
  `https://data.source.coop/portolan-mirrors/pgc-dems/rema/rema-mosaics-v2-0-10m/index/tiles.parquet`.
- 1,523 rows, 2007-11-27 to 2021-10-26. Asset keys with an href: `count`, `dem`, `hillshade`, `mad`, `maxdate`, `metadata`, `mindate`.
- The COG CRS is Antarctic Polar Stereographic (EPSG:3031); transform your point before sampling.


<!-- Every row is a 10m tile of version 2.0:
SELECT id FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/rema/rema-mosaics-v2-0-10m/index/tiles.parquet') WHERE gsd <> 10 OR "pgc:release_version" <> '2.0' LIMIT 1
-->

## Recipes

A regional read: the tiles whose footprints meet a box of 10 by 4 degrees around the point,
and the bytes of their DEMs. The `bbox` covering column prefilters; `ST_Intersects` keeps only
real overlaps (a polar or antimeridian tile's bbox can overlap a box its footprint misses):

```sql
INSTALL httpfs; LOAD httpfs; INSTALL spatial; LOAD spatial;
SET s3_region = 'us-west-2';
SELECT count(*) AS tiles, round(sum(assets.dem."file:size") / 1e9, 2) AS dem_gb
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/rema/rema-mosaics-v2-0-10m/index/tiles.parquet')
WHERE bbox.xmin <= -80.62 AND bbox.xmax >= -90.62 AND bbox.ymin <= -76.52 AND bbox.ymax >= -80.52
  AND ST_Intersects(geometry, ST_MakeEnvelope(-90.62, -80.52, -80.62, -76.52));
```

The tiles that cover a point, with the URL of each DEM COG:

```sql
INSTALL httpfs; LOAD httpfs; INSTALL spatial; LOAD spatial;
SET s3_region = 'us-west-2';
SELECT id, "pgc:num_components" AS dems, assets.dem.href AS dem
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/rema/rema-mosaics-v2-0-10m/index/tiles.parquet')
WHERE ST_Intersects(geometry, ST_Point(-85.62, -78.52));
```
