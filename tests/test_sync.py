#!/usr/bin/env python3
"""tools/sync.py's probe decides correctly, offline.

The bucket listing and the walk of the publisher's STAC are stubbed. The
checks cover the decision: a cell catalog's ETag is all a collection's
digest depends on; an unchanged bucket does nothing and leaves
tools/upstream.json alone; a changed, added or removed cell marks only its
collection; --force marks one; an empty listing stops the run rather than
emptying a collection; a product PGC adds is reported, never added; the
changed cells handed to the rebuild are the right ones; a cell checkpoint
that disagrees with tools/upstream.json stops the rebuild; and the work
directories may not overlap.

Run: python3 tests/test_sync.py
"""
from __future__ import annotations

import json
import shutil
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

# A checkpoint that disagrees with tools/upstream.json stops the rebuild
# before anything is built, and names the recovery.
with tempfile.TemporaryDirectory() as td:
    t = Path(td)
    (t / "tools").mkdir()
    (t / "tools" / "stats.json").write_text(json.dumps({"collections": {c0["id"]: {"partitions": {}}}}))
    real_tools, real_download = sync.TOOLS, sync.download
    sync.TOOLS = t / "tools"
    sync.download = lambda url, dst: (dst.parent.mkdir(parents=True, exist_ok=True),
                                      sync.write_cells({"a1": "zz"}, dst))
    try:
        sync.rebuild(c0["id"], {"a1": "e1"}, t / "data", t / "work", False, False,
                     sync.digest({"a1": "e1"}))
        check(False, "a checkpoint that disagrees with upstream.json was used")
    except SystemExit as exc:
        check("--force" in str(exc), f"a bad checkpoint stopped with {exc}")
    finally:
        sync.TOOLS, sync.download = real_tools, real_download

# --publish-pending: data (only if staged), metadata, then checkpoint; the
# marker goes only after the last step; a failure keeps it.
with tempfile.TemporaryDirectory() as td:
    t = Path(td)
    for has_data, fail_at in ((True, None), (False, None), (True, "publish.py")):
        stage = t / f"stage-{has_data}-{fail_at}"
        (stage / "data" / "x").mkdir(parents=True)
        (stage / "data" / "x" / "f.parquet").write_text("x")
        (stage / "checkpoint" / "x").mkdir(parents=True)
        (stage / "checkpoint" / "x" / "cells.parquet").write_text("x")
        real_pending, real_run = sync.PENDING, sync.run
        sync.PENDING = t / "pending.json"
        shutil.copytree(sync.ROOT / "catalog", stage / "catalog")
        sync.PENDING.write_text(json.dumps({"data": str(stage / "data"), "checkpoint": str(stage / "checkpoint"),
                                            "catalog": str(stage / "catalog"), "has_data": has_data,
                                            "collections": ["c"], "files": sync.manifest(stage)}))
        calls = []

        def fake_run(*cmd, **kw):
            calls.append((Path(str(cmd[1])).name, str(cmd[-1])))
            if fail_at and Path(str(cmd[1])).name == fail_at:
                raise RuntimeError("upload failed")

        sync.run = fake_run
        real_verify = sync.verify_published_catalog
        sync.verify_published_catalog = lambda files: None
        try:
            sync.publish_pending()
            ok = True
        except RuntimeError:
            ok = False
        finally:
            sync.run = real_run
            sync.verify_published_catalog = real_verify
        names = [c[0] + ":" + Path(c[1]).name for c in calls]
        if fail_at:
            check(not ok and sync.PENDING.exists() and names == ["upload_data.py:data", "publish.py:--confirm"],
                  f"a failed publish: {names}, marker kept {sync.PENDING.exists()}")
        else:
            want = (["upload_data.py:data"] if has_data else []) + ["publish.py:--confirm",
                                                                    "upload_data.py:checkpoint"]
            check(ok and names == want and not sync.PENDING.exists(),
                  f"publish order {names}, marker kept {sync.PENDING.exists()}")
        sync.PENDING = real_pending
    # A staged file gone missing after the marker: refused, nothing uploaded.
    stage = t / "stage-tampered"
    (stage / "data").mkdir(parents=True)
    (stage / "data" / "a.parquet").write_text("a")
    (stage / "data" / "b.parquet").write_text("b")
    (stage / "checkpoint").mkdir()
    (stage / "checkpoint" / "cells.parquet").write_text("c")
    shutil.copytree(sync.ROOT / "catalog", stage / "catalog")
    real_pending, real_run = sync.PENDING, sync.run
    sync.PENDING = t / "pending.json"
    sync.PENDING.write_text(json.dumps({"data": str(stage / "data"), "checkpoint": str(stage / "checkpoint"),
                                        "catalog": str(stage / "catalog"), "has_data": True,
                                        "collections": ["c"], "files": sync.manifest(stage)}))
    (stage / "data" / "b.parquet").unlink()
    calls = []
    sync.run = lambda *cmd, **kw: calls.append(cmd)
    try:
        sync.publish_pending()
        refused = False
    except SystemExit:
        refused = True
    finally:
        sync.run, sync.PENDING = real_run, real_pending
    check(refused and not calls, "a generation with a missing staged file was published")

# Partition times: only the changed year moves.
import compute_stats  # noqa: E402
prev = {"partitions": {"year=2020": {"rows": 1, "file_checksum": "a", "updated": "T0"},
                       "year=2021": {"rows": 2, "file_checksum": "b", "updated": "T0"}}}
new = {"partitions": {"year=2020": {"rows": 1, "file_checksum": "a"},
                      "year=2021": {"rows": 3, "file_checksum": "c"},
                      "year=2022": {"rows": 1, "file_checksum": "d"}}}
compute_stats.carry_partition_times(prev, new, "T1")
check([new["partitions"][k]["updated"] for k in sorted(new["partitions"])] == ["T0", "T1", "T1"],
      f"partition times: {new['partitions']}")
# A newly retired year gets this sync's time; one retired before keeps its own.
prev2 = {"partitions": {}, "retired_updated": {"year=2015": "T0"}}
new2 = {"partitions": {}, "retired": ["year=2015", "year=2016"]}
compute_stats.carry_partition_times(prev2, new2, "T1")
check(new2["retired_updated"] == {"year=2015": "T0", "year=2016": "T1"}, f"retired times: {new2}")

check(sync.overlaps(Path("/a/b"), Path("/a/b/c")) and sync.overlaps(Path("/a/b"), Path("/a/b"))
      and not sync.overlaps(Path("/a/b"), Path("/a/c")), "overlaps() is wrong")

if failures:
    raise SystemExit(f"FAIL: {len(failures)} sync check(s)")
print("OK: the sync probe marks exactly the changed collections and cells")
