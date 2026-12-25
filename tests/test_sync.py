#!/usr/bin/env python3
"""tools/sync.py's probe decides correctly, offline.

The bucket listing and the walk of the publisher's STAC are stubbed. The
checks cover the decision: a cell catalog's ETag is all a collection's
digest depends on; an unchanged bucket does nothing and leaves
tools/upstream.json alone; a changed, added or removed cell marks only its
collection; --force marks one; an empty listing stops the run rather than
emptying a collection; a product PGC adds is reported, never added; and
the changed cells handed to the rebuild are the right ones.

Run: python3 tests/test_sync.py
"""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import sync  # noqa: E402
from pgc import COLLECTIONS  # noqa: E402

failures: list[str] = []


def check(ok: bool, what: str) -> None:
    if not ok:
        failures.append(what)
        print(f"error  {what}")


def listing(c: dict, cells: dict[str, str]) -> list[tuple]:
    rows = [(f"{c['prefix']}{cell}.json", 100, etag, None) for cell, etag in cells.items()]
    # Noise the probe must ignore: a VRT beside the cells, and a file in a cell folder.
    rows.append((f"{c['prefix'][:-1]}_dem_tiles.vrt", 5, "v", None))
    rows.append((f"{c['prefix']}x/x.json", 5, "y", None))
    return rows


BUCKET = {c["id"]: {"a1": "e1", "b2": "e2"} for c in COLLECTIONS}


def run_probe(bucket: dict, state: dict | None, force: set[str] = frozenset(),
              extra: set[str] = frozenset()):
    by_prefix = {c["prefix"]: c for c in COLLECTIONS}
    sync.top_level = lambda prefix: listing(by_prefix[prefix], bucket[by_prefix[prefix]["id"]])
    sync.upstream_products = lambda: {c["prefix"].rstrip("/") for c in COLLECTIONS} | set(extra)
    with tempfile.TemporaryDirectory() as td:
        sync.UPSTREAM = Path(td) / "upstream.json"
        if state is not None:
            sync.UPSTREAM.write_text(json.dumps(state))
        before = sync.UPSTREAM.read_text() if state is not None else None
        result = sync.probe(set(force))
        after = sync.UPSTREAM.read_text() if sync.UPSTREAM.exists() else None
    check(before == after, "the probe wrote tools/upstream.json")
    return result


def state_of(bucket: dict) -> dict:
    return {"collections": {cid: {"cells": len(cells), "digest": sync.digest(cells)}
                            for cid, cells in bucket.items()}}


c0 = COLLECTIONS[0]
check(sync.cells_of(c0, listing(c0, {"a1": "e1"})) == {"a1": "e1"}, "cells_of reads noise as cells")
check(sync.digest({"a": "1", "b": "2"}) == sync.digest({"b": "2", "a": "1"}), "digest depends on order")
check(sync.digest({"a": "1"}) != sync.digest({"a": "2"}), "digest ignores an ETag")

state = state_of(BUCKET)
now, changed, extra = run_probe(BUCKET, state)
check(changed == [], f"an unchanged bucket marked {changed}")
check(extra == [], f"an unchanged STAC reported {extra}")

for what, cells in (("rewritten", {"a1": "e9", "b2": "e2"}), ("added", {"a1": "e1", "b2": "e2", "c3": "e3"}),
                    ("removed", {"a1": "e1"})):
    bucket = {**BUCKET, c0["id"]: cells}
    now, changed, _ = run_probe(bucket, state)
    check(changed == [c0["id"]], f"a {what} cell marked {changed}")

now, changed, _ = run_probe(BUCKET, state, force={COLLECTIONS[3]["id"]})
check(changed == [COLLECTIONS[3]["id"]], f"--force marked {changed}")

now, changed, _ = run_probe(BUCKET, None)
check(len(changed) == len(COLLECTIONS), "no state did not mark every collection")

now, changed, extra = run_probe(BUCKET, state, extra={"arcticdem/strips/s2s043/2m"})
check(extra == ["arcticdem/strips/s2s043/2m"] and changed == [], f"a new product: {extra}, {changed}")

try:
    run_probe({**BUCKET, c0["id"]: {}}, state)
    check(False, "an empty listing did not stop the probe")
except SystemExit as exc:
    check("refusing" in str(exc), f"an empty listing stopped with {exc}")

# The cells handed to the rebuild.
old = {"a1": "e1", "b2": "e2", "gone": "e0"}
new = {"a1": "e1", "b2": "e5", "c3": "e3"}
check(sync.changed_cells(old, new) == ["b2", "c3", "gone"], f"changed cells {sync.changed_cells(old, new)}")

# The cell state round-trips through Parquet.
with tempfile.TemporaryDirectory() as td:
    p = Path(td) / "cells.parquet"
    sync.write_cells(new, p)
    check(sync.read_cells(p) == new, "the cell state does not round-trip")

if failures:
    raise SystemExit(f"FAIL: {len(failures)} sync check(s)")
print("OK: the sync probe marks exactly the changed collections and cells")
