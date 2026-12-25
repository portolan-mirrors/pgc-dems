# AGENTS.md: ArcticDEM DEM mosaic v3.0, 10m

STAC-GeoParquet index of PGC's `arcticdem-mosaics-v3.0-10m` collection, one row per mosaic tile.
The column semantics shared by every mosaic collection are in the
[project AGENTS.md](../AGENTS.md#mosaics); read it first. Specific to this one:

- Index: `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v3-0-10m/index/tiles.parquet`; over HTTPS,
  `https://data.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v3-0-10m/index/tiles.parquet`.
- 2,488 rows, 2008-02-15 to 2017-09-10. Asset keys with an href: `dem`, `metadata`.
- The COG CRS is NSIDC Sea Ice Polar Stereographic North (EPSG:3413); transform your point before sampling.


<!-- Every row is a 10m tile of version 3.0:
SELECT id FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v3-0-10m/index/tiles.parquet') WHERE gsd <> 10 OR "pgc:release_version" <> '3.0' LIMIT 1
-->

## Recipes

The tiles whose newest contributing strip is oldest: where v3.0 is most out of date, and v4.1 or the strips are the better source:

```sql
INSTALL httpfs; LOAD httpfs;
SET s3_region = 'us-west-2';
SELECT id, end_datetime AS newest_strip, "pgc:num_components" AS pairs
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v3-0-10m/index/tiles.parquet')
ORDER BY end_datetime LIMIT 5;
```
