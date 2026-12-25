#!/usr/bin/env python3
"""Keep the mirror current with PGC's bucket, rebuilding only what changed.

    python3 tools/sync.py --probe-only      # cheap check; exit 0 either way
    python3 tools/sync.py [--dry-run] [--force ID,...] [--data-dir DIR]

Probe (a few dozen LIST requests). Each product prefix in tools/pgc.py, for
example arcticdem/strips/s2s042/2m/, holds one small STAC catalog per cell
(<cell>.json) beside the cell folders. A delimiter listing of the prefix
returns those catalogs' ETags without touching the folders. Their sorted
(cell, ETag) list hashes to a digest per collection, compared with
tools/upstream.json, the state of the last sync. When PGC adds, removes or
rewrites a cell's items it rewrites that cell's catalog, so the digest moves.
The probe also walks the top of PGC's static STAC and reports any product
(a new strip or mosaic version) not in tools/pgc.py; it never adds one.

Rebuild, per changed collection:
1. The cell ETags of the last sync come from the bucket
   (<project>/<id>/sync/cells.parquet, published with the data). The cells
   whose ETag is new or different, or that disappeared, are the changed cells.
2. tools/list_bucket.py lists only those cells' folders, and
   tools/fetch_items.py fetches only their item JSON.
3. The published index partitions are downloaded, and tools/build_index.py
   --update-from replaces the changed cells' rows. Untouched partitions keep
   their published bytes.
4. Strips: tools/build_footprints.py rebuilds the footprints and density
   overview. Mosaics: tools/make_overview.py rebuilds the overview only when
   asked with --overviews (PGC does not edit released mosaics).
5. tools/compute_stats.py, tools/make_catalog.py and tools/render_thumbnail.py
   (when chiitiler answers on --port) regenerate the metadata.
6. The files to upload are hard-linked into --changed-dir, for
   tools/upload_data.py --force, and tools/upstream.json is rewritten.

Outputs for GitHub Actions go to $GITHUB_OUTPUT: changed (probe, true,
false), changed_dir, and notices (new upstream products).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools"
sys.path.insert(0, str(TOOLS))
from pgc import BUCKET_URL, BY_ID, COLLECTIONS, PUBLIC, STAC_ROOT, index_file, overview_source  # noqa: E402

UPSTREAM = TOOLS / "upstream.json"
PY = sys.executable


def output(key: str, value: str) -> None:
    path = os.environ.get("GITHUB_OUTPUT")
    if path:
        with open(path, "a") as f:
            f.write(f"{key}={value}\n")
    print(f"{key}={value}")


def get_json(url: str):
    with urllib.request.urlopen(url, timeout=120) as r:
        return json.load(r)


def top_level(prefix: str) -> list[tuple]:
    """(key, size, etag, last_modified) of the objects directly under prefix."""
    from list_bucket import list_all_nonrecursive
    return list_all_nonrecursive(prefix)


def cells_of(c: dict, rows: list[tuple]) -> dict[str, str]:
    """cell -> ETag of its STAC catalog, from a top-level listing."""
    out = {}
    for key, _size, etag, _lm in rows:
        name = key[len(c["prefix"]):]
        if name.endswith(".json") and "/" not in name:
            out[name[:-5]] = etag
    return out


def digest(cells: dict[str, str]) -> str:
    h = hashlib.sha256()
    for cell in sorted(cells):
        h.update(f"{cell} {cells[cell]}\n".encode())
    return h.hexdigest()


def upstream_products() -> set[str]:
    """Every <project>/<kind>/<version>/<res> collection reachable in PGC's static STAC."""
    found = set()

    def children(url):
        return [ln["href"] for ln in get_json(url).get("links", []) if ln.get("rel") == "child"]

    for p in children(STAC_ROOT):                 # arcticdem.json
        for k in children(p):                     # arcticdem/strips.json
            for v in children(k):                 # arcticdem/strips/s2s042.json
                for r in children(v):             # arcticdem/strips/s2s042/2m.json
                    found.add(r.removeprefix(BUCKET_URL + "/").removesuffix(".json"))
    return found


def probe(force: set[str]) -> tuple[dict, list[str], list[str]]:
    state = json.loads(UPSTREAM.read_text()) if UPSTREAM.exists() else {"collections": {}}
    now = {}
    changed = []
    for c in COLLECTIONS:
        cells = cells_of(c, top_level(c["prefix"]))
        if not cells:
            raise SystemExit(f"{c['prefix']}: no cell catalogs listed; refusing to treat "
                             "the collection as emptied")
        now[c["id"]] = {"cells": len(cells), "digest": digest(cells), "_cells": cells}
        old = state["collections"].get(c["id"], {})
        if c["id"] in force or old.get("digest") != now[c["id"]]["digest"]:
            changed.append(c["id"])
        print(f"{c['id']}: {len(cells)} cells, "
              f"{'changed' if c['id'] in changed else 'unchanged'}")
    known = {c["prefix"].rstrip("/") for c in COLLECTIONS}
    try:
        extra = sorted(upstream_products() - known)
    except OSError as exc:
        print(f"warning: could not walk the publisher's STAC: {exc}")
        extra = []
    for e in extra:
        print(f"notice: the publisher's STAC lists {e}, which this catalog does not mirror")
    return now, changed, extra


def run(*cmd, **kw):
    print("+", " ".join(str(x) for x in cmd), flush=True)
    subprocess.run([str(x) for x in cmd], check=True, **kw)


def download(url: str, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_suffix(dst.suffix + ".part")
    with urllib.request.urlopen(url, timeout=600) as r, open(tmp, "wb") as f:
        shutil.copyfileobj(r, f, 1 << 20)
    tmp.rename(dst)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 22), b""):
            h.update(chunk)
    return h.hexdigest()


def write_cells(cells: dict[str, str], path: Path) -> None:
    import pyarrow as pa
    import pyarrow.parquet as pq
    path.parent.mkdir(parents=True, exist_ok=True)
    names = sorted(cells)
    pq.write_table(pa.table({"cell": names, "etag": [cells[n] for n in names]}), path,
                   compression="zstd")


def read_cells(path: Path) -> dict[str, str]:
    import pyarrow.parquet as pq
    t = pq.read_table(path).to_pydict()
    return dict(zip(t["cell"], t["etag"]))


def changed_cells(old: dict[str, str], now: dict[str, str]) -> list[str]:
    """Cells that are new, whose catalog ETag moved, or that disappeared."""
    return sorted({k for k, v in now.items() if old.get(k) != v} | (set(old) - set(now)))


def rebuild(cid: str, cells_now: dict[str, str], data: Path, work: Path, overviews: bool) -> list[Path]:
    """Rebuild one collection in data/; return the files that must upload."""
    c = BY_ID[cid]
    rel = f"{c['project']}/{cid}"
    stats = json.loads((TOOLS / "stats.json").read_text())["collections"][cid]
    w = work / cid
    if w.exists():
        shutil.rmtree(w)
    w.mkdir(parents=True)
    # 1. The published index and the cell state it was built from, checked
    #    against the checksums recorded in git.
    old_index = w / "old-index"
    for key, p in stats["partitions"].items():
        sub = index_file(key)
        dst = old_index / sub
        download(f"{PUBLIC}/{rel}/index/{sub}", dst)
        if "1220" + sha256(dst) != p["file_checksum"]:
            raise SystemExit(f"{rel}/index/{sub}: the bucket's copy does not match "
                             "tools/stats.json; something else wrote it")
    download(f"{PUBLIC}/{rel}/sync/cells.parquet", w / "cells-old.parquet")
    cells_old = read_cells(w / "cells-old.parquet")
    changed = changed_cells(cells_old, cells_now)
    print(f"{cid}: {len(changed)} changed cells: {', '.join(changed[:20])}"
          f"{' ...' if len(changed) > 20 else ''}")
    # 2. List and fetch only those cells.
    from list_bucket import list_cells, write_listing
    listing = w / "listing.parquet"
    write_listing(list_cells(c["prefix"], [x for x in changed if x in cells_now]), listing)
    items = w / "items"
    items.mkdir()
    fetch = [x for x in changed if x in cells_now]
    if fetch:
        run(PY, TOOLS / "fetch_items.py", listing, items, *fetch)
    # 3. Replace their rows.
    out_index = data / rel / "index"
    if out_index.exists():
        shutil.rmtree(out_index)
    args = [PY, TOOLS / "build_index.py", items, listing, out_index, w / "index.json",
            "--update-from", old_index, "--cells", ",".join(changed)]
    if c["kind"] == "strips":
        args.append("--by-year")
    run(*args)
    summary = json.loads((w / "index.json").read_text())
    uploads = [out_index / index_file(k)
               for k in summary.get("touched", [])]
    gone = set(stats["partitions"]) - set(summary["partitions"])
    if gone:
        # A year whose last strip went: its partition item goes from the
        # catalog, and the stale object stays until deleted by hand.
        print(f"notice: {cid} lost partitions {sorted(gone)}; delete them from the bucket by hand")
    # 4. Derived files.
    if c["kind"] == "strips":
        run(PY, TOOLS / "build_footprints.py", out_index, data / rel, w)
        uploads += [data / rel / "footprints.pmtiles", data / rel / "overview.tif"]
    else:
        ov = data / rel / "overview.tif"
        if overviews or not ov.exists():
            if overviews:
                # The system python: make_overview.py needs the GDAL bindings.
                run("/usr/bin/python3", TOOLS / "make_overview.py",
                    BY_ID[overview_source(c)]["vrt"], ov, w / "overview",
                    "--zmax", "4500" if c["project"] == "rema" else "3500")
                uploads.append(ov)
            else:
                download(f"{PUBLIC}/{rel}/overview.tif", ov)
    # The cell state goes up with the data it describes.
    write_cells(cells_now, data / rel / "sync" / "cells.parquet")
    uploads.append(data / rel / "sync" / "cells.parquet")
    return uploads


def ensure_unchanged_inputs(data: Path, cid: str) -> None:
    """compute_stats reads the overview of every collection it measures."""
    c = BY_ID[cid]
    rel = f"{c['project']}/{cid}"
    for name in ("overview.tif",) + (("footprints.pmtiles",) if c["kind"] == "strips" else ()):
        if not (data / rel / name).exists():
            download(f"{PUBLIC}/{rel}/{name}", data / rel / name)


def init_state(listings: Path, data: Path) -> int:
    import duckdb
    state = {"collections": {}}
    for c in COLLECTIONS:
        rows = duckdb.connect().execute(
            f"SELECT key, size, etag, last_modified FROM read_parquet('{listings}/{c['listing']}.parquet') "
            f"WHERE key NOT LIKE '{c['prefix']}%/%'").fetchall()
        cells = cells_of(c, rows)
        write_cells(cells, data / c["project"] / c["id"] / "sync" / "cells.parquet")
        state["collections"][c["id"]] = {"cells": len(cells), "digest": digest(cells)}
        print(c["id"], len(cells), "cells")
    UPSTREAM.write_text(json.dumps(state, indent=1, sort_keys=True) + "\n")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--probe-only", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--force", default="", help="comma-separated collection ids to rebuild")
    ap.add_argument("--overviews", action="store_true",
                    help="also rebuild a changed mosaic's overview from PGC's 32 m VRT")
    ap.add_argument("--data-dir", type=Path, default=Path(os.environ.get("RUNNER_TEMP", "/tmp")) / "pgc-data")
    ap.add_argument("--work-dir", type=Path, default=Path(os.environ.get("RUNNER_TEMP", "/tmp")) / "pgc-work")
    ap.add_argument("--changed-dir", type=Path,
                    default=Path(os.environ.get("RUNNER_TEMP", "/tmp")) / "pgc-changed")
    ap.add_argument("--port", type=int, default=13601)
    ap.add_argument("--state-from-listings", type=Path,
                    help="first build only: write the cell state and tools/upstream.json from the "
                         "full listings the index was built from (tools/list_bucket.py output)")
    a = ap.parse_args()
    if a.state_from_listings:
        return init_state(a.state_from_listings, a.data_dir)
    force = {x for x in a.force.split(",") if x}
    for x in force:
        if x not in BY_ID:
            raise SystemExit(f"unknown collection {x}")
    now, changed, extra = probe(force)
    output("notices", ";".join(extra))
    if not changed:
        output("changed", "false")
        return 0
    if a.probe_only:
        output("changed", "probe")
        return 0
    if a.dry_run:
        print("dry run: would rebuild " + ", ".join(changed))
        output("changed", "false")
        return 0
    synced = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    a.work_dir.mkdir(parents=True, exist_ok=True)
    uploads = []
    for cid in changed:
        uploads += rebuild(cid, now[cid]["_cells"], a.data_dir, a.work_dir, a.overviews)
    for cid in changed:
        ensure_unchanged_inputs(a.data_dir, cid)
    run(PY, TOOLS / "compute_stats.py", a.data_dir, a.work_dir, synced, *changed)
    run(PY, TOOLS / "make_catalog.py")
    try:
        urllib.request.urlopen(f"http://localhost:{a.port}/health", timeout=5)
        subprocess.run([PY, TOOLS / "render_thumbnail.py", a.data_dir, "--port", str(a.port), *changed])
    except OSError:
        print("chiitiler is not running: the previous thumbnails stay")
    run(PY, TOOLS / "make_catalog.py")
    state = {"collections": {cid: {k: v for k, v in s.items() if not k.startswith("_")}
                             for cid, s in now.items()}}
    UPSTREAM.write_text(json.dumps(state, indent=1, sort_keys=True) + "\n")
    if a.changed_dir.exists():
        shutil.rmtree(a.changed_dir)
    for f in uploads:
        dst = a.changed_dir / f.relative_to(a.data_dir)
        dst.parent.mkdir(parents=True, exist_ok=True)
        os.link(f, dst)
    output("changed_dir", str(a.changed_dir))
    output("changed", "true")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
