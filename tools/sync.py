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
   (<project>/<id>/sync/cells.parquet), checked against the digest in
   tools/upstream.json. The cells whose ETag is new or different, or that
   disappeared, are the changed cells.
2. tools/list_bucket.py lists only those cells' folders, and
   tools/fetch_items.py fetches only their item JSON.
3. The published index partitions are downloaded, checked against
   tools/stats.json, and tools/build_index.py --update-from replaces the
   changed cells' rows. Partitions whose rows did not change keep their
   published bytes; a year that lost its last row becomes an empty file.
4. Strips: tools/build_footprints.py rebuilds the footprints and density
   overview. Mosaics: tools/make_overview.py rebuilds the overview only when
   asked with --overviews (PGC does not edit released mosaics).
5. tools/compute_stats.py, tools/make_catalog.py and tools/render_thumbnail.py
   (when chiitiler answers on --port) regenerate the metadata.
6. The files to upload are staged in <work-dir>/stage-data, for
   tools/upload_data.py --force; the new cell checkpoints in
   <work-dir>/stage-checkpoint, to upload after the metadata. Only then is
   tools/upstream.json rewritten.

--force ID rebuilds a collection from all of PGC's current item JSON,
trusting neither the published index nor the checkpoint: the recovery for
an in-place item edit and for a run that published but did not commit.

Outputs for GitHub Actions go to $GITHUB_OUTPUT: changed (probe, true,
false), changed_dir, checkpoint_dir, has_data (whether changed_dir holds
anything) and notices (new upstream products).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools"
sys.path.insert(0, str(TOOLS))
from render_thumbnail import GATE_FAILED  # noqa: E402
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


def rebuild(cid: str, cells_now: dict[str, str], data: Path, work: Path, overviews: bool,
            forced: bool, state_digest: str | None) -> tuple[list[Path], Path]:
    """Rebuild one collection in data/.

    Returns the files to upload with the data, and the cell checkpoint, which
    uploads last, once the data and metadata are up: a checkpoint ahead of
    its data would hide the cells that still need rebuilding.

    forced: rebuild every cell from PGC's current item JSON, trusting neither
    the published index nor the checkpoint. It is the recovery for an edit no
    cell catalog shows, and for a run that published but did not commit.
    """
    c = BY_ID[cid]
    rel = f"{c['project']}/{cid}"
    stats = json.loads((TOOLS / "stats.json").read_text())["collections"][cid]
    w = work / cid
    if w.exists():
        shutil.rmtree(w)
    w.mkdir(parents=True)
    from list_bucket import list_cells, write_listing
    listing = w / "listing.parquet"
    items = w / "items"
    items.mkdir()
    out_index = data / rel / "index"

    def build(*extra):
        # build_index.py replaces out_index only after its checks pass. Every
        # year file the bucket holds and the build does not is written empty.
        retire = sorted(published_parts(rel)) if c["kind"] == "strips" else []
        run(*args, *extra, *(["--retire", ",".join(retire)] if retire else []))

    # The checkpoint of a first build may sit in the data tree; this run's
    # goes up separately, last, so the old one must not travel with the data.
    (data / rel / "sync" / "cells.parquet").unlink(missing_ok=True)

    args = [PY, TOOLS / "build_index.py", items, listing, out_index, w / "index.json"]
    if c["kind"] == "strips":
        args.append("--by-year")
    if forced:
        print(f"{cid}: forced, rebuilding all {len(cells_now)} cells")
        write_listing(list_cells(c["prefix"], list(cells_now)), listing)
        run(PY, TOOLS / "fetch_items.py", listing, items)
        build()
    else:
        # 1. The cell state of the last sync, which must be the one git
        #    recorded, and the published index, which must match the
        #    checksums in tools/stats.json.
        download(f"{PUBLIC}/{rel}/sync/cells.parquet", w / "cells-old.parquet")
        cells_old = read_cells(w / "cells-old.parquet")
        if state_digest is not None and digest(cells_old) != state_digest:
            raise SystemExit(f"{rel}/sync/cells.parquet does not match tools/upstream.json: an "
                             f"earlier run stopped part-way. Rerun with --force {cid}")
        old_index = w / "old-index"
        for key, p in stats["partitions"].items():
            sub = index_file(key)
            dst = old_index / sub
            download(f"{PUBLIC}/{rel}/index/{sub}", dst)
            if "1220" + sha256(dst) != p["file_checksum"]:
                raise SystemExit(f"{rel}/index/{sub}: the bucket's copy does not match "
                                 f"tools/stats.json: an earlier run published but did not commit, "
                                 f"or something else wrote it. Rerun with --force {cid}")
        changed = changed_cells(cells_old, cells_now)
        print(f"{cid}: {len(changed)} changed cells: {', '.join(changed[:20])}"
              f"{' ...' if len(changed) > 20 else ''}")
        # 2. List and fetch only those cells, and 3. replace their rows.
        fetch = [x for x in changed if x in cells_now]
        write_listing(list_cells(c["prefix"], fetch), listing)
        if fetch:
            run(PY, TOOLS / "fetch_items.py", listing, items, *fetch)
        build("--update-from", old_index, "--cells", ",".join(changed))
    summary = json.loads((w / "index.json").read_text())
    parts = sorted(summary["partitions"]) if forced else summary.get("touched", [])
    retired = summary.get("retired", [])
    if retired:
        print(f"notice: {cid} has retired partitions {retired}: they stay in the bucket, empty")
    uploads = [out_index / index_file(k) for k in parts + retired]
    # 4. Derived files.
    if c["kind"] == "strips":
        run(PY, TOOLS / "build_footprints.py", out_index, data / rel, w)
        uploads += [data / rel / "footprints.pmtiles", data / rel / "overview.tif"]
    else:
        ov = data / rel / "overview.tif"
        if overviews:
            # The system python: make_overview.py needs the GDAL bindings.
            run("/usr/bin/python3", TOOLS / "make_overview.py",
                BY_ID[overview_source(c)]["vrt"], ov, w / "overview",
                "--zmax", "4500" if c["project"] == "rema" else "3500")
            uploads.append(ov)
        elif not ov.exists():
            download(f"{PUBLIC}/{rel}/overview.tif", ov)
    checkpoint = w / "checkpoint" / rel / "sync" / "cells.parquet"
    write_cells(cells_now, checkpoint)
    return uploads, checkpoint


def published_parts(rel: str) -> set[str]:
    """The year=YYYY partitions of a collection's index in the bucket, by an
    anonymous S3 listing of data.source.coop."""
    import xml.etree.ElementTree as ET
    bucket, prefix = PUBLIC.removeprefix("https://data.source.coop/").split("/", 1)
    prefix = f"{prefix}/{rel}/index/"
    ns = {"s3": "http://s3.amazonaws.com/doc/2006-03-01/"}
    out, token = set(), None
    while True:
        q = {"list-type": "2", "prefix": prefix, "delimiter": "/"}
        if token:
            q["continuation-token"] = token
        url = f"https://data.source.coop/{bucket}?{urllib.parse.urlencode(q)}"
        with urllib.request.urlopen(url, timeout=120) as r:
            root = ET.fromstring(r.read())
        for p in root.findall("s3:CommonPrefixes/s3:Prefix", ns):
            name = p.text[len(prefix):].strip("/")
            if name.startswith("year="):
                out.add(name)
        token = root.findtext("s3:NextContinuationToken", default=None, namespaces=ns)
        if not token:
            return out


def overlaps(a: Path, b: Path) -> bool:
    a, b = a.resolve(), b.resolve()
    return a == b or a in b.parents or b in a.parents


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
    # The two upload trees are the sync's own, inside the work directory,
    # which may not overlap the data or this repository.
    for x, y in ((a.data_dir, a.work_dir), (a.work_dir, ROOT), (a.data_dir, ROOT)):
        if overlaps(x, y):
            raise SystemExit(f"{x} and {y} overlap: the data and work directories must be "
                             "separate from each other and from the repository")
    changed_dir, checkpoint_dir = a.work_dir / "stage-data", a.work_dir / "stage-checkpoint"
    # A generation staged by an earlier run and not yet published would be
    # lost if this run replaced it while git keeps its metadata.
    pending = [d for d in (changed_dir, checkpoint_dir) if d.exists() and any(d.iterdir())]
    if pending:
        raise SystemExit(f"{', '.join(map(str, pending))} hold an unpublished generation: publish "
                         "it (AGENTS.md, Publishing), then delete the directories, before syncing again")
    synced = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    a.work_dir.mkdir(parents=True, exist_ok=True)
    state = json.loads(UPSTREAM.read_text())["collections"] if UPSTREAM.exists() else {}
    uploads, checkpoints = [], []
    for cid in changed:
        up, cp = rebuild(cid, now[cid]["_cells"], a.data_dir, a.work_dir, a.overviews,
                         cid in force or cid not in state, state.get(cid, {}).get("digest"))
        uploads += up
        checkpoints.append(cp)
    for cid in changed:
        ensure_unchanged_inputs(a.data_dir, cid)
    # From here the tracked metadata changes. Until both upload trees are
    # staged, a failure puts it back, so a retry still checks the published
    # partitions against the checksums of the last published generation.
    backup = a.work_dir / "tracked-backup"
    if backup.exists():
        shutil.rmtree(backup)
    shutil.copytree(ROOT / "catalog", backup / "catalog")
    for name in ("stats.json", "schemas.json"):
        shutil.copy2(TOOLS / name, backup / name)
    try:
        regenerate_and_stage(a, changed, synced, uploads, checkpoints, changed_dir, checkpoint_dir)
    except BaseException:
        shutil.rmtree(ROOT / "catalog")
        shutil.copytree(backup / "catalog", ROOT / "catalog")
        for name in ("stats.json", "schemas.json"):
            shutil.copy2(backup / name, TOOLS / name)
        for d in (changed_dir, checkpoint_dir):
            if d.exists():
                shutil.rmtree(d)
        raise
    state = {"collections": {cid: {k: v for k, v in s.items() if not k.startswith("_")}
                             for cid, s in now.items()}}
    UPSTREAM.write_text(json.dumps(state, indent=1, sort_keys=True) + "\n")
    output("changed_dir", str(changed_dir))
    output("checkpoint_dir", str(checkpoint_dir))
    # A cell can change without changing any row (a rewritten catalog):
    # then there is no data to upload, only metadata and the checkpoint.
    output("has_data", "true" if uploads else "false")
    output("changed", "true")
    return 0


def regenerate_and_stage(a, changed, synced, uploads, checkpoints, changed_dir, checkpoint_dir):
    run(PY, TOOLS / "compute_stats.py", a.data_dir, a.work_dir, synced, *changed)
    run(PY, TOOLS / "make_catalog.py")
    try:
        urllib.request.urlopen(f"http://localhost:{a.port}/health", timeout=5)
        up = True
    except OSError:
        up = False
        print("chiitiler is not running: the previous thumbnails stay")
    if up:
        r = subprocess.run([PY, TOOLS / "render_thumbnail.py", "--port", str(a.port), a.data_dir, *changed])
        if r.returncode == GATE_FAILED:
            print("a thumbnail failed its blank check: the previous one stays")
        elif r.returncode != 0:
            raise SystemExit(f"render_thumbnail.py exited {r.returncode}")
    run(PY, TOOLS / "make_catalog.py")
    # Stage both upload trees; tools/upstream.json moves only after.
    for f in uploads:
        stage(f, changed_dir / f.relative_to(a.data_dir))
    for cp in checkpoints:
        stage(cp, checkpoint_dir / cp.relative_to(cp.parents[3]))


def stage(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.link(src, dst)
    except OSError:  # another filesystem
        shutil.copy2(src, dst)


if __name__ == "__main__":
    raise SystemExit(main())
