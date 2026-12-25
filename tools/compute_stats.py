#!/usr/bin/env python3
"""Measure the built indexes and derived files into tools/stats.json.

Usage: compute_stats.py DATA_DIR WORK_DIR SYNCED [COLLECTION_ID ...]

DATA_DIR is the staging tree (data_dir in catalog.publish.yaml), laid out as
the bucket: <project>/<collection>/{index/,overview.tif,footprints.pmtiles}.
WORK_DIR holds each collection's index.json (from build_index.py) and, for
strips, footprints.json (from build_footprints.py). SYNCED is the UTC time
the publisher's STAC was read, written to the collections whose stats change.

With collection ids, only those are measured; the others keep their entry.
Every number make_catalog.py prints comes from here. The index column
names and types go to tools/schemas.json.
"""
import hashlib
import json
import sys
from pathlib import Path

import duckdb
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pgc import COLLECTIONS, BY_ID, index_file  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "tools" / "stats.json"
SCHEMAS = ROOT / "tools" / "schemas.json"


def simple_type(t: str) -> str:
    """A short type name for table:columns: nested types are named, not spelled out."""
    t = t.upper()
    # The list suffix first: STRUCT(...)[] is a list of structs.
    if t.endswith("[]"):
        return f"list<{simple_type(t[:-2])}>"
    if t.startswith("STRUCT"):
        return "struct"
    if t.startswith("GEOMETRY"):
        return "geometry"
    return {"VARCHAR": "string", "BIGINT": "int64", "INTEGER": "int32", "DOUBLE": "double",
            "BOOLEAN": "boolean", "TIMESTAMP WITH TIME ZONE": "timestamp with time zone"}.get(t, t.lower())


def schema_of(c: dict, data: Path) -> list:
    base = data / c["project"] / c["id"] / "index"
    glob = f"{base}/year=*/items.parquet" if c["kind"] == "strips" else f"{base}/tiles.parquet"
    con = duckdb.connect()
    con.execute("INSTALL spatial; LOAD spatial")
    rows = con.execute(f"DESCRIBE SELECT * FROM read_parquet('{glob}', hive_partitioning = false)").fetchall()
    return [[r[0], simple_type(r[1])] for r in rows]


def file_info(path: Path) -> dict:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 22), b""):
            h.update(chunk)
    return {"file_size": path.stat().st_size, "file_checksum": "1220" + h.hexdigest()}


def iso(ts) -> str:
    return ts.strftime("%Y-%m-%dT%H:%M:%SZ")


def missing_assets(con, base: Path) -> list[str]:
    """Assets the publisher's items name but the bucket lacks: no file:size."""
    glob = f"{base}/index/**/*.parquet"
    keys = [r[0] for r in con.execute(f"""
        SELECT unnest(struct_keys(assets)) FROM
        (SELECT assets FROM read_parquet('{glob}', hive_partitioning = false) LIMIT 1)""").fetchall()]
    out = []
    for k in keys:
        out += [r[0] for r in con.execute(f"""
            SELECT assets."{k}".href FROM read_parquet('{glob}', hive_partitioning = false)
            WHERE assets."{k}".href IS NOT NULL AND assets."{k}"."file:size" IS NULL""").fetchall()]
    return sorted(out)


def measure(c: dict, data: Path, work: Path) -> dict:
    base = data / c["project"] / c["id"]
    summary = json.loads((work / c["id"] / "index.json").read_text())
    con = duckdb.connect()
    con.execute("SET TimeZone = 'UTC'")
    strips = c["kind"] == "strips"
    t0, t1 = ("datetime", "datetime") if strips else ("start_datetime", "end_datetime")
    parts = {}
    for key, p in sorted(summary["partitions"].items()):
        f = base / "index" / index_file(key)
        r = con.execute(f"""
            SELECT count(*), min(bbox.xmin), min(bbox.ymin), max(bbox.xmax), max(bbox.ymax),
                   min({t0}), max({t1})
            FROM read_parquet('{f}')""").fetchone()
        if r[0] != p["rows"]:
            raise SystemExit(f"{f}: {r[0]} rows, the build said {p['rows']}")
        parts[key] = {"rows": r[0], "bbox": [round(v, 6) for v in r[1:5]],
                      "start": iso(r[5]), "end": iso(r[6]),
                      "file_size": p["size"], "file_checksum": "1220" + p["sha256"]}
    allp = list(parts.values())
    st = {
        "rows": summary["rows"],
        "partitions": parts,
        "bbox": [min(p["bbox"][0] for p in allp), min(p["bbox"][1] for p in allp),
                 max(p["bbox"][2] for p in allp), max(p["bbox"][3] for p in allp)],
        "start": min(p["start"] for p in allp),
        "end": max(p["end"] for p in allp),
        "newest_published": summary["newest_published"][:10],
        "assets": summary["assets"],
        "index_bytes": sum(p["file_size"] for p in allp),
        "overview": file_info(base / "overview.tif"),
        "missing_assets": missing_assets(con, base),
        # Years that held strips once and are now empty files under the glob.
        "retired": summary.get("retired", []),
    }
    if strips:
        st["footprints"] = file_info(base / "footprints.pmtiles")
        st["footprints"].update(json.loads((work / c["id"] / "footprints.json").read_text()))
    else:
        r = con.execute(f"""SELECT min("pgc:num_components"), max("pgc:num_components"),
                                   median("pgc:num_components")
                            FROM read_parquet('{base}/index/tiles.parquet')""").fetchone()
        st["components"] = {"min": r[0], "max": r[1], "median": r[2]}
    r = con.execute(f"""SELECT min(published), max(published), count(*) FILTER (WHERE "proj:code" IS NULL AND "proj:shape" IS NULL
                                                                  AND "proj:transform" IS NULL AND "proj:bbox" IS NULL)
                        FROM read_parquet('{base}/index/**/*.parquet', hive_partitioning = false)""").fetchone()
    st["published"] = [r[0].strftime("%Y-%m-%d"), r[1].strftime("%Y-%m-%d")]
    st["null_proj_code"] = r[2]
    desc = con.execute(f"""DESCRIBE SELECT * FROM read_parquet('{base}/index/**/*.parquet',
                           hive_partitioning = false)""").fetchall()
    cols = {x[0] for x in desc}
    # Asset keys with an href, and in how many rows: the docs list these.
    first = next(iter(sorted((base / "index").rglob("*.parquet"))))
    keys = [f.name for f in pq.read_schema(first).field("assets").type]
    counts = con.execute("SELECT " + ", ".join(f'count(assets."{k}".href)' for k in keys) +
                         f" FROM read_parquet('{base}/index/**/*.parquet', hive_partitioning = false)"
                         ).fetchone()
    st["asset_keys"] = {k: v for k, v in zip(keys, counts) if v}
    # Rows with a value, per top-level column: the README schema table.
    names = [x[0] for x in desc]
    filled = con.execute("SELECT " + ", ".join(f'count("{k}")' for k in names) +
                         f" FROM read_parquet('{base}/index/**/*.parquet', hive_partitioning = false)"
                         ).fetchone()
    st["non_null"] = dict(zip(names, filled))
    if "proj:epsg" in cols:
        st["null_proj_with_epsg"] = con.execute(f"""SELECT count(*) FILTER (WHERE "proj:code" IS NULL
                AND "proj:shape" IS NULL AND "proj:transform" IS NULL AND "proj:bbox" IS NULL
                AND "proj:epsg" IS NOT NULL) FROM read_parquet('{base}/index/**/*.parquet',
                hive_partitioning = false)""").fetchone()[0]
    return st


def carry_partition_times(prev: dict, new: dict, synced: str) -> None:
    """Each partition keeps its own time of last change: one whose file and
    stats are unchanged keeps the previous time; the rest get synced."""
    for key, p in new["partitions"].items():
        q = dict(prev.get("partitions", {}).get(key, {}))
        was = q.pop("updated", None)
        p["updated"] = was if was and q == p else synced
    # A retired year's time is when it was retired: its decade catalog lost
    # an item then.
    before = prev.get("retired_updated", {})
    new["retired_updated"] = {k: before.get(k, synced) for k in new.get("retired", [])}


def main() -> None:
    data, work, synced = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    only = sys.argv[4:]
    for cid in only:
        if cid not in BY_ID:
            raise SystemExit(f"unknown collection {cid}")
    old = json.loads(OUT.read_text()) if OUT.exists() else {"collections": {}}
    schemas = json.loads(SCHEMAS.read_text()) if SCHEMAS.exists() else {}
    colls = old["collections"]
    for c in COLLECTIONS:
        if only and c["id"] not in only:
            continue
        new = measure(c, data, work)
        schemas[c["id"]] = schema_of(c, data)
        prev = colls.get(c["id"], {})
        carry_partition_times(prev, new, synced)
        same = {k: v for k, v in prev.items() if k != "synced"} == new
        new["synced"] = prev["synced"] if same and "synced" in prev else synced
        colls[c["id"]] = new
        print(c["id"], new["rows"], "rows", "unchanged" if same else "updated")
    missing = [c["id"] for c in COLLECTIONS if c["id"] not in colls]
    if missing:
        raise SystemExit(f"no stats for {missing}")
    out = {"collections": {c["id"]: colls[c["id"]] for c in COLLECTIONS}}
    out["synced"] = max(v["synced"] for v in out["collections"].values())
    out["rasterio_check"] = old.get("rasterio_check", {})
    OUT.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    SCHEMAS.write_text(json.dumps({c["id"]: schemas[c["id"]] for c in COLLECTIONS}, indent=1) + "\n")


if __name__ == "__main__":
    main()
