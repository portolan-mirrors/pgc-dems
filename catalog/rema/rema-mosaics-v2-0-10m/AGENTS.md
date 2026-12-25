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

How many unique stereo pairs went into each tile, as a histogram: where REMA's surface rests on few pairs, its `mad` and `count` rasters deserve a look:

```sql
INSTALL httpfs; LOAD httpfs;
SET s3_region = 'us-west-2';
SELECT least(("pgc:num_components" // 25) * 25, 200) AS pairs_from, count(*) AS tiles
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/rema/rema-mosaics-v2-0-10m/index/tiles.parquet')
GROUP BY ALL ORDER BY pairs_from;
```
