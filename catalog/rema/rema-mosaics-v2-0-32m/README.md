# REMA DEM mosaic v2.0, 32m

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/pgc-dems/rema/rema-mosaics-v2-0-32m/collection.json) · [Source repository](https://github.com/portolan-mirrors/pgc-dems) · [Report a problem](https://github.com/portolan-mirrors/pgc-dems/issues) · [Hosting repository](https://source.coop/portolan-mirrors/pgc-dems)

> Agents and scripts: read [AGENTS.md](AGENTS.md) first. It has the column quirks and
> queries that were run against the published files.

An index of the 1,523 tiles of the REMA DEM mosaic v2.0 at 32m, one row per tile, as STAC-GeoParquet. A mosaic tile combines many strip DEMs of different dates into one surface (median-style method). Each row links the files in PGC's public AWS bucket (10,661 files, 120 GB); nothing is copied. The index is split into one file. Query it at `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/rema/rema-mosaics-v2-0-32m/index/tiles.parquet`.

## What the data is

Each row is one 100 by 100 km tile in Antarctic Polar Stereographic (EPSG:3031), with heights in metres above the WGS84 ellipsoid.
Ids follow `<supertile>_<resolution>_<version>`. Each row links `dem`, `hillshade`, `mad`, `count`, `mindate`, `maxdate`, `metadata`
(see `assets` in [collection.json](collection.json) for what each is).

Mosaic v2.0 was released in October 2022 (median-style method). The 32m tiles are a reduced-resolution version of the 2 m surface, for regional work. How strips, mosaics, versions and resolutions relate is in the [catalog README](../../README.md#strips-and-mosaics).

## Quickstart

The whole continent at 32 m: tiles, DEM bytes and the date span of the strips:

```sql
INSTALL httpfs; LOAD httpfs;
SET s3_region = 'us-west-2';
SELECT count(*) AS tiles, round(sum(assets.dem."file:size") / 1e9, 2) AS dem_gb,
       min(start_datetime) AS first_strip, max(end_datetime) AS last_strip
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/rema/rema-mosaics-v2-0-32m/index/tiles.parquet');
```

The tiles that cover a point, with the URL of each DEM COG:

```sql
INSTALL httpfs; LOAD httpfs; INSTALL spatial; LOAD spatial;
SET s3_region = 'us-west-2';
SELECT id, "pgc:num_components" AS pairs, assets.dem.href AS dem
FROM read_parquet('s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/rema/rema-mosaics-v2-0-32m/index/tiles.parquet')
WHERE ST_Intersects(geometry, ST_Point(-85.62, -78.52));
```

Open any linked COG with GDAL, rasterio or another COG reader. PGC's bucket allows anonymous
reads, range requests and cross-origin requests from any origin.

### Read an elevation with rasterio

Find the tile that covers a point in the index, then sample its DEM COG in place:

<!-- no-test -->
```python
import duckdb, rasterio
from rasterio.warp import transform

lon, lat = -85.62, -78.52
href = duckdb.sql(f"""
  INSTALL httpfs; LOAD httpfs; INSTALL spatial; LOAD spatial;
  SELECT assets.dem.href FROM read_parquet('https://data.source.coop/portolan-mirrors/pgc-dems/rema/rema-mosaics-v2-0-32m/index/tiles.parquet')
  WHERE ST_Intersects(geometry, ST_Point({lon}, {lat}))""").fetchall()[0][0]
with rasterio.open(href) as src:
    xs, ys = transform("EPSG:4326", src.crs, [lon], [lat])
    print(href, next(src.sample([(xs[0], ys[0])]))[0])
```

Run on 2026-12-25, it printed `https://pgc-opendata-dems.s3.us-west-2.amazonaws.com/rema/mosaics/v2.0/32m/31_18/31_18_32m_v2.0_dem.tif` and `4497.8594`: metres above the WGS84 ellipsoid.

## Checksums

Of the 10,661 files this collection links (120 GB), 7,780 carry
an MD5 `file:checksum` (8 GB); the rest are multipart objects with only
`file:size`. The [project README](../README.md#checksums) explains why.

## Visuals

- **Shaded relief tinted by elevation** (default)

Each style's description is the `description` of its asset with the `style` role in [collection.json](collection.json).

## Schema

One row per PGC item, in [stac-geoparquet](https://github.com/stac-utils/stac-geoparquet) form,
with 31 columns. Their names, types and descriptions are in `table:columns`
of [collection.json](collection.json); the [project README](../README.md#columns) describes them
once for all mosaics. Every column has a value in all 1,523 rows.

## Partitions

| Partition | Rows | First | Last | File |
|---|---:|---|---|---|
| all tiles | 1,523 | 2007-11-27 | 2021-10-26 | [tiles.parquet](https://data.source.coop/portolan-mirrors/pgc-dems/rema/rema-mosaics-v2-0-32m/index/tiles.parquet) (3.3 MB) |

## Known limitations

- None measured: every asset href in the 1,523 rows is an object in PGC's bucket, and every row has its projection fields.

The limits all mosaics share are in the [project README](../README.md#uses-and-limits).

## Provenance

Built from every item JSON under PGC's [static STAC catalog](https://pgc-opendata-dems.s3.us-west-2.amazonaws.com/rema/mosaics/v2.0/32m.json) for this
collection (1,523 items; the newest `published` date is 2022-10-19), by the
method in the [project README](../README.md#provenance). A [daily job](https://github.com/portolan-mirrors/pgc-dems/blob/main/.github/workflows/sync.yml)
rebuilds the cells PGC changes; this collection's index or another file hosted for it (such
as its overview) last changed on 2026-12-25.

## Licence and citation

CC BY 4.0 ([legal code](https://creativecommons.org/licenses/by/4.0/legalcode)). Acknowledge PGC in any published work with: "DEMs provided by the Byrd Polar and Climate Research Center and the Polar Geospatial Center under NSF-OPP awards 1043681, 1542736, 1543501, 1559691, 1810976, and 2129685."
The [project README](../README.md#licence-and-citation) has the rest of PGC's acknowledgement
policy. Cite:

> Howat, Ian, et al., 2022, “The Reference Elevation Model of Antarctica – Mosaics, Version 2”, https://doi.org/10.7910/DVN/EBW8UC, Harvard Dataverse, V1, [Date Accessed].

Contact for this catalog: nissim@radiant.earth.
