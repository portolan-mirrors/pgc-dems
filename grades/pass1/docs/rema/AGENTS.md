# AGENTS.md: REMA

The REMA collections of this catalog. Each one indexes one product of the Polar
Geospatial Center (PGC) as STAC-GeoParquet and links the COGs in PGC's bucket.

| Collection id | Index |
|---|---|
| [`rema-strips-s2s042-2m`](rema-strips-s2s042-2m/AGENTS.md) | `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s042-2m/index/year=*/items.parquet` |
| [`rema-strips-s2s041-2m`](rema-strips-s2s041-2m/AGENTS.md) | `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/rema/rema-strips-s2s041-2m/index/year=*/items.parquet` |
| [`rema-mosaics-v2-0-2m`](rema-mosaics-v2-0-2m/AGENTS.md) | `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/rema/rema-mosaics-v2-0-2m/index/tiles.parquet` |
| [`rema-mosaics-v2-0-10m`](rema-mosaics-v2-0-10m/AGENTS.md) | `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/rema/rema-mosaics-v2-0-10m/index/tiles.parquet` |
| [`rema-mosaics-v2-0-32m`](rema-mosaics-v2-0-32m/AGENTS.md) | `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/rema/rema-mosaics-v2-0-32m/index/tiles.parquet` |

Pick the collection, then read its AGENTS.md. Strips are dated single-pair DEMs for change over
time; mosaics are one seamless surface per version and resolution. Where a project has two strip
releases, they cover different periods: s2s042 adds mostly recent strips and does not replace
s2s041, so query both for a full time series. PGC still serves the older mosaic versions, so they are listed
too.
