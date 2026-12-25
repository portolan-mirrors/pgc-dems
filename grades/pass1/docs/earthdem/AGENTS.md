# AGENTS.md: EarthDEM

The EarthDEM collections of this catalog. Each one indexes one product of the Polar
Geospatial Center (PGC) as STAC-GeoParquet and links the COGs in PGC's bucket.

| Collection id | Index |
|---|---|
| [`earthdem-strips-s2s041-2m`](earthdem-strips-s2s041-2m/AGENTS.md) | `s3://us-west-2.opendata.source.coop/portolan-mirrors/pgc-dems/earthdem/earthdem-strips-s2s041-2m/index/year=*/items.parquet` |

Pick the collection, then read its AGENTS.md. Strips are dated single-pair DEMs for change over
time; mosaics are one seamless surface per version and resolution. Where a project has two strip
releases, they cover different periods: s2s042 adds mostly recent strips and does not replace
s2s041, so query both for a full time series. PGC still serves the older mosaic versions, so they are listed
too.
