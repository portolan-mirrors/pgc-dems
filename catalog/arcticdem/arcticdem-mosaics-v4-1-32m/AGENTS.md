# AGENTS.md: ArcticDEM DEM mosaic v4.1, 32m

STAC-GeoParquet index of PGC's `arcticdem-mosaics-v4.1-32m` collection, one row per mosaic tile.
The column semantics shared by every mosaic collection are in the
[project AGENTS.md](../AGENTS.md#mosaics); read it first. Specific to this one:

- Index: `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v4-1-32m/index/tiles.parquet`; over HTTPS,
  `https://data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v4-1-32m/index/tiles.parquet`.
- 2,485 rows, 2007-11-05 to 2021-11-09. Asset keys with an href: `count`, `datamask`, `dem`, `hillshade`, `mad`, `maxdate`, `metadata`, `mindate`.
- The COG CRS is NSIDC Sea Ice Polar Stereographic North (EPSG:3413); transform your point before sampling.


<!-- Every row is a 32m tile of version 4.1:
SELECT id FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v4-1-32m/index/tiles.parquet') WHERE gsd <> 32 OR "pgc:release_version" <> '4.1' LIMIT 1
-->

## Recipes

The whole domain at 32 m: how many tiles and DEM bytes a full download takes:

```sql
INSTALL httpfs; LOAD httpfs;
SET s3_region = 'us-west-2';
SELECT count(*) AS tiles, round(sum(assets.dem."file:size") / 1e9, 2) AS dem_gb,
       min(start_datetime) AS first_strip, max(end_datetime) AS last_strip
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v4-1-32m/index/tiles.parquet');
```

The tiles built from the most strip DEMs, where the `count` and `mad` rasters say the most:

```sql
INSTALL httpfs; LOAD httpfs;
SET s3_region = 'us-west-2';
SELECT id, "pgc:num_components" AS dems, assets.count.href AS count_cog, assets.mad.href AS mad_cog
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v4-1-32m/index/tiles.parquet')
ORDER BY dems DESC LIMIT 5;
```

The tiles that cover a point, with the URL of each DEM COG:

```sql
INSTALL httpfs; LOAD httpfs; INSTALL spatial; LOAD spatial;
SET s3_region = 'us-west-2';
SELECT id, "pgc:num_components" AS dems, assets.dem.href AS dem
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v4-1-32m/index/tiles.parquet')
WHERE ST_Intersects(geometry, ST_Point(-38.46, 72.58));
```
