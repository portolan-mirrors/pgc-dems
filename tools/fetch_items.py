#!/usr/bin/env python3
"""Fetch the publisher's item JSON for one product prefix, one NDJSON per cell.

Usage: fetch_items.py LISTING.parquet OUT_DIR [CELL ...]

The listing (from list_bucket.py) names every item JSON: a key of the form
<project>/<kind>/<version>/<res>/<cell>/<name>.json. Items are written as
compact JSON with every value kept, one per line, to OUT_DIR/<cell>.ndjson,
sorted by key, with a <cell>.sig beside it: a hash of the cell's item keys and ETags in the
listing. A full fetch (no CELL given) skips a cell whose shard and .sig
match the listing, refetches the others, and deletes the shards of cells the
listing no longer has. Naming cells fetches exactly those.
Anonymous GETs to the bucket's HTTPS endpoint, in-region, 16 at a time.
"""
import hashlib
import json
import sys
import concurrent.futures as cf
from collections import defaultdict
from pathlib import Path

import duckdb
import urllib3

BASE = "https://pgc-opendata-dems.s3.us-west-2.amazonaws.com/"
http = urllib3.PoolManager(maxsize=16, retries=urllib3.Retry(total=8, backoff_factor=0.5,
                                                              status_forcelist=(500, 502, 503, 504)))


def item_keys(listing):
    """cell -> its item JSON keys, and cell -> a signature of their keys and ETags."""
    rows = duckdb.connect().execute(f"""
        select key, etag from read_parquet('{listing}')
        where key like '%.json' and len(string_split(key, '/')) = 6
        order by key""").fetchall()
    cells = defaultdict(list)
    sig = defaultdict(hashlib.sha256)
    for k, etag in rows:
        cell = k.split("/")[4]
        cells[cell].append(k)
        sig[cell].update(f"{k} {etag}\n".encode())
    return cells, {c: h.hexdigest() for c, h in sig.items()}


def get(key):
    r = http.request("GET", BASE + key)
    if r.status != 200:
        raise RuntimeError(f"{key}: HTTP {r.status}")
    return json.dumps(json.loads(r.data), separators=(",", ":"))


def main():
    listing, out = sys.argv[1], Path(sys.argv[2])
    only = set(sys.argv[3:])
    out.mkdir(parents=True, exist_ok=True)
    cells, sigs = item_keys(listing)
    todo = [c for c in sorted(cells) if (not only or c in only)]
    done = 0
    # Resume: a shard is reused only if it was fetched for the same item keys
    # and ETags as this listing names (its .sig sidecar). On a full fetch, the
    # shards of cells the listing no longer has are removed.
    if not only:
        for f in out.glob("*.ndjson"):
            if f.stem not in cells:
                f.unlink()
                f.with_suffix(".sig").unlink(missing_ok=True)

    def current(c):
        sig = out / f"{c}.sig"
        return (out / f"{c}.ndjson").exists() and sig.exists() and sig.read_text() == sigs[c]

    todo = [c for c in todo if only or not current(c)]
    with cf.ThreadPoolExecutor(16) as ex:
        batch = []
        for i, cell in enumerate(todo):
            batch.append(cell)
            if sum(len(cells[c]) for c in batch) < 2000 and i + 1 < len(todo):
                continue
            keys = [k for c in batch for k in cells[c]]
            got = dict(zip(keys, ex.map(get, keys)))
            for c in batch:
                target = out / f"{c}.ndjson"
                tmp = target.with_suffix(".tmp")
                tmp.write_text("\n".join(got[k] for k in cells[c]) + "\n")
                tmp.rename(target)
                (out / f"{c}.sig").write_text(sigs[c])
                done += len(cells[c])
            batch = []
    print(f"{listing}: {done} items in {len(todo)} cells", flush=True)


if __name__ == "__main__":
    main()
