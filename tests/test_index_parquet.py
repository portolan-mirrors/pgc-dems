#!/usr/bin/env python3
"""Every collection has its STAC-GeoParquet index, and the metadata says so.

Strip collections: one year item per partition in tools/stats.json, each
with a `data` asset at ../../index/year=<Y>/items.parquet. Mosaic
collections: a collection-level `data` asset at ./index/tiles.parquet. In
both, the declared columns include the stac-geoparquet core (id,
stac_version, bbox, geometry, assets), and the asset's file:size and
file:checksum are the measured ones.

When the built files are on disk (data_dir in catalog.publish.yaml), each
one must exist, match its checksum and hold those columns. CI has no data,
so there it checks the metadata only.

Run: python3 tests/test_index_parquet.py
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from pgc import COLLECTIONS, index_file  # noqa: E402

CORE = {"id", "stac_version", "bbox", "geometry", "assets"}
CATALOG = ROOT / "catalog"
STATS = json.loads((ROOT / "tools" / "stats.json").read_text())["collections"]
failures: list[str] = []


def check(ok: bool, what: str) -> None:
    if not ok:
        failures.append(what)
        print(f"error  {what}")


def data_dir() -> Path | None:
    for line in (ROOT / "catalog.publish.yaml").read_text().splitlines():
        if line.startswith("data_dir:"):
            d = (ROOT / line.split(":", 1)[1].strip()).resolve()
            return d if d.is_dir() else None
    return None


DATA = data_dir()
checked_files = 0

for c in COLLECTIONS:
    rel = f"{c['project']}/{c['id']}"
    cdir = CATALOG / rel
    coll = json.loads((cdir / "collection.json").read_text())
    st = STATS[c["id"]]
    names = {col["name"] for col in coll.get("table:columns", [])}
    check(CORE <= names, f"{rel}: table:columns lacks {sorted(CORE - names)}")
    assets = []  # (asset dict, index-relative path, partition key)
    if c["kind"] == "strips":
        years = sorted(cdir.glob("*/year-*/year-*.json"))
        keys = sorted(f"year={p.stem.split('-')[1]}" for p in years)
        check(keys == sorted(st["partitions"]), f"{rel}: year items {keys} != partitions in stats.json")
        for p in years:
            item = json.loads(p.read_text())
            a = item["assets"].get("data", {})
            y = p.stem.split("-")[1]
            check(a.get("href") == f"../../index/year={y}/items.parquet", f"{p}: data href {a.get('href')}")
            check(a.get("type") == "application/vnd.apache.parquet", f"{p}: data type {a.get('type')}")
            assets.append((a, index_file(f"year={y}"), f"year={y}"))
    else:
        a = coll.get("assets", {}).get("data", {})
        check(a.get("href") == "./index/tiles.parquet", f"{rel}: data href {a.get('href')}")
        assets.append((a, index_file("all"), "all"))
    for a, path, key in assets:
        p = st["partitions"][key]
        check(a.get("file:size") == p["file_size"] and a.get("file:checksum") == p["file_checksum"],
              f"{rel}/index/{path}: file:size or file:checksum differ from stats.json")
        if DATA is None:
            continue
        f = DATA / rel / "index" / path
        if not f.exists():
            check(False, f"{f} is missing")
            continue
        check("1220" + hashlib.sha256(f.read_bytes()).hexdigest() == p["file_checksum"],
              f"{f}: sha256 differs from stats.json")
        import pyarrow.parquet as pq
        cols = set(pq.read_schema(f).names)
        check(CORE <= cols, f"{f}: lacks columns {sorted(CORE - cols)}")
        checked_files += 1

if failures:
    raise SystemExit(f"FAIL: {len(failures)} index check(s)")
where = f"{checked_files} files on disk checked" if DATA else "metadata only (no data_dir)"
print(f"OK: all {len(COLLECTIONS)} collections have their STAC-GeoParquet index; {where}")
