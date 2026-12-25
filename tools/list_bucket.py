#!/usr/bin/env python3
"""List the PGC open-DEM bucket into one Parquet file per product prefix.

Anonymous, in-region (us-west-2) LIST requests; free to us. Each output row is
key, size, etag (quotes stripped), last_modified. Prefixes are discovered with
delimiter listing down to the tile directory, then listed in parallel.

Usage: list_bucket.py OUT_DIR [PREFIX ...]
Default prefixes: every <project>/<strips|mosaics>/<version>/<res>/ in the bucket.
"""
import sys
import concurrent.futures as cf
from pathlib import Path

import boto3
import pyarrow as pa
import pyarrow.parquet as pq
from botocore import UNSIGNED
from botocore.config import Config

BUCKET = "pgc-opendata-dems"
PROJECTS = ("arcticdem", "earthdem", "rema")
s3 = boto3.client("s3", region_name="us-west-2",
                  config=Config(signature_version=UNSIGNED, max_pool_connections=32,
                                retries={"max_attempts": 10, "mode": "adaptive"}))


def prefixes(prefix):
    out = []
    for page in s3.get_paginator("list_objects_v2").paginate(Bucket=BUCKET, Prefix=prefix, Delimiter="/"):
        out += [p["Prefix"] for p in page.get("CommonPrefixes", [])]
    return out


def list_all(prefix):
    rows = []
    for page in s3.get_paginator("list_objects_v2").paginate(Bucket=BUCKET, Prefix=prefix):
        for o in page.get("Contents", []):
            rows.append((o["Key"], o["Size"], o["ETag"].strip('"'), o["LastModified"]))
    return rows


def list_all_nonrecursive(prefix):
    """The objects directly under prefix: for a product, its per-cell STAC catalogs."""
    rows = []
    for page in s3.get_paginator("list_objects_v2").paginate(Bucket=BUCKET, Prefix=prefix, Delimiter="/"):
        for o in page.get("Contents", []):
            rows.append((o["Key"], o["Size"], o["ETag"].strip('"'), o["LastModified"]))
    return rows


def write_listing(rows, path):
    t = pa.table({"key": [r[0] for r in rows], "size": [r[1] for r in rows],
                  "etag": [r[2] for r in rows], "last_modified": [r[3] for r in rows]})
    pq.write_table(t.sort_by("key"), path, compression="zstd")


def list_cells(prefix, cells):
    """The objects of the named cells of one product, plus the product's top level."""
    rows = list_all_nonrecursive(prefix)
    with cf.ThreadPoolExecutor(16) as ex:
        for r in ex.map(list_all, [f"{prefix}{c}/" for c in sorted(cells)]):
            rows += r
    return rows


def product_prefixes():
    out = []
    for proj in PROJECTS:
        for kind in prefixes(f"{proj}/"):
            for ver in prefixes(kind):
                out += prefixes(ver)
    return out


def main():
    outdir = Path(sys.argv[1])
    outdir.mkdir(parents=True, exist_ok=True)
    todo = sys.argv[2:] or product_prefixes()
    for prod in todo:
        tiles = prefixes(prod)
        rows = list_all_nonrecursive(prod)
        with cf.ThreadPoolExecutor(16) as ex:
            for r in ex.map(list_all, tiles):
                rows += r
        name = prod.strip("/").replace("/", "_")
        write_listing(rows, outdir / f"{name}.parquet")
        print(f"{prod}\t{len(rows)} objects\t{sum(r[1] for r in rows)/1e12:.2f} TB", flush=True)


if __name__ == "__main__":
    main()
