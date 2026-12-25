# AGENTS.md: REMA DEM mosaic v2.0, 2m

STAC-GeoParquet index of PGC's `rema-mosaics-v2.0-2m` collection, one row per mosaic tile.
The column semantics shared by every mosaic collection are in the
[project AGENTS.md](../AGENTS.md#mosaics); read it first. Specific to this one:

- Index: `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/rema/rema-mosaics-v2-0-2m/index/tiles.parquet`; over HTTPS,
  `https://data.source.coop/portolan-mirrors/pgc-dems/rema/rema-mosaics-v2-0-2m/index/tiles.parquet`.
- 5,800 rows, 2007-11-27 to 2021-10-26. Asset keys with an href: `count`, `dem`, `hillshade`, `mad`, `maxdate`, `metadata`, `mindate`.
- The COG CRS is Antarctic Polar Stereographic (EPSG:3031); transform your point before sampling.


<!-- Every row is a 2m tile of version 2.0:
SELECT id FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/rema/rema-mosaics-v2-0-2m/index/tiles.parquet') WHERE gsd <> 2 OR "pgc:release_version" <> '2.0' LIMIT 1
-->

## Recipes

The 2 m subtiles over Thwaites Glacier, with the date span of the strips merged into each and the URL of its `mad` raster (median absolute deviation):

```sql
INSTALL httpfs; LOAD httpfs; INSTALL spatial; LOAD spatial;
SET s3_region = 'us-west-2';
SET TimeZone = 'UTC';
SELECT id, start_datetime::DATE AS first_strip, end_datetime::DATE AS last_strip,
       assets.mad.href AS mad_cog
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/rema/rema-mosaics-v2-0-2m/index/tiles.parquet')
WHERE ST_DWithin(geometry, ST_Point(-106.8, -75.5), 0.5)
ORDER BY id;
```
