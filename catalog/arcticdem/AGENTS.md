# AGENTS.md: ArcticDEM

The ArcticDEM collections of this catalog. Each one indexes one product of the Polar
Geospatial Center (PGC) as STAC-GeoParquet and links the COGs in PGC's bucket.

| Collection id | Index |
|---|---|
| [`arcticdem-strips-s2s042-2m`](arcticdem-strips-s2s042-2m/AGENTS.md) | `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s042-2m/index/year=*/items.parquet` |
| [`arcticdem-strips-s2s041-2m`](arcticdem-strips-s2s041-2m/AGENTS.md) | `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-strips-s2s041-2m/index/year=*/items.parquet` |
| [`arcticdem-mosaics-v4-1-2m`](arcticdem-mosaics-v4-1-2m/AGENTS.md) | `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v4-1-2m/index/tiles.parquet` |
| [`arcticdem-mosaics-v4-1-10m`](arcticdem-mosaics-v4-1-10m/AGENTS.md) | `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v4-1-10m/index/tiles.parquet` |
| [`arcticdem-mosaics-v4-1-32m`](arcticdem-mosaics-v4-1-32m/AGENTS.md) | `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v4-1-32m/index/tiles.parquet` |
| [`arcticdem-mosaics-v3-0-2m`](arcticdem-mosaics-v3-0-2m/AGENTS.md) | `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v3-0-2m/index/tiles.parquet` |
| [`arcticdem-mosaics-v3-0-10m`](arcticdem-mosaics-v3-0-10m/AGENTS.md) | `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v3-0-10m/index/tiles.parquet` |
| [`arcticdem-mosaics-v3-0-32m`](arcticdem-mosaics-v3-0-32m/AGENTS.md) | `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/arcticdem/arcticdem-mosaics-v3-0-32m/index/tiles.parquet` |

Pick the collection, then read its AGENTS.md. Strips are dated single-pair DEMs for change over
time; mosaics are one seamless surface per version and resolution. Where a project has two strip
releases, they cover different periods: s2s042 adds mostly recent strips and does not replace
s2s041, so query both for a full time series. PGC still serves the older mosaic versions, so they are listed
too.
