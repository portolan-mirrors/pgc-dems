#!/usr/bin/env python3
"""Fetch the publisher's item JSON for one product prefix, one NDJSON per cell.

Usage: fetch_items.py LISTING.parquet OUT_DIR [CELL ...]

The listing (from list_bucket.py) names every item JSON: a key of the form
<project>/<kind>/<version>/<res>/<cell>/<name>.json. Items are written
verbatim, one per line, to OUT_DIR/<cell>.ndjson, sorted by key.
Anonymous GETs to the bucket's HTTPS endpoint, in-region, 16 at a time.
"""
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
    rows = duckdb.connect().execute(f"""
        select key from read_parquet('{listing}')
        where key like '%.json' and len(string_split(key, '/')) = 6
        order by key""").fetchall()
    cells = defaultdict(list)
    for (k,) in rows:
        cells[k.split("/")[4]].append(k)
    return cells


def get(key):
    r = http.request("GET", BASE + key)
    if r.status != 200:
        raise RuntimeError(f"{key}: HTTP {r.status}")
    return json.dumps(json.loads(r.data), separators=(",", ":"))


def main():
    listing, out = sys.argv[1], Path(sys.argv[2])
    only = set(sys.argv[3:])
    out.mkdir(parents=True, exist_ok=True)
    cells = item_keys(listing)
    todo = [c for c in sorted(cells) if (not only or c in only)]
    done = 0
    todo = [c for c in todo if only or not (out / f"{c}.ndjson").exists()]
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
                done += len(cells[c])
            batch = []
    print(f"{listing}: {done} items in {len(todo)} cells", flush=True)


if __name__ == "__main__":
    main()
