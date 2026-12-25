#!/usr/bin/env python3
"""Build one collection's STAC-GeoParquet index from the publisher's item JSON.

Usage: build_index.py ITEMS_DIR LISTING.parquet OUT_DIR SUMMARY.json [--by-year]

ITEMS_DIR holds <cell>.ndjson files written by tools/fetch_items.py, the
publisher's item JSON verbatim. LISTING is the bucket listing of the same
product prefix from tools/list_bucket.py.

Each item is kept as the publisher wrote it, with two additions per asset,
taken from the listing: `file:size` (bytes), and `file:checksum` when S3
holds the object as a single part, whose ETag is then the MD5 of the bytes
(multihash d50110 + hex). Multipart objects get no checksum: their ETag is
not a digest of the file, and hashing them would mean reading about 550 TB.
Two other changes: a null `proj:geometry` (item or asset) is dropped, because
stac-geoparquet cannot encode it; and a relative asset href (`./<file>`, in
a few s2s041 items) is made absolute against the item's self link, since
relative to this index it would point into our bucket.

With --by-year, rows go to OUT_DIR/year=<YYYY>/items.parquet by the year of
`datetime` (strips). Without it, all rows go to OUT_DIR/tiles.parquet
(mosaics). Rows are ordered by cell, then id. One Arrow schema is inferred
over the whole collection and used for every partition, so the partitions
read as one table.

Guards: ids are unique; at most 20 asset hrefs are missing from the listing
(a few of PGC's items name files the bucket lacks; more means a bad listing); the
rows on disk equal the items read; each item's `pgc:geocell` (strips) or
`pgc:supertile` (mosaics) names the directory it sits in, which the sync
relies on to replace one cell's rows. SUMMARY.json gets the rows, size and
sha256 of each partition.

With --update-from INDEX --cells A,B the build starts from a published
index instead: it keeps every row outside the named cells, and ITEMS_DIR
(fetched for those cells only) supplies their new rows. LISTING then needs
only those cells' objects. A partition whose rows did not change keeps the
published file byte for byte; SUMMARY.json lists the others as `touched`.
A year that loses its last row is written as an empty partition with the
same schema, so the published glob stops reading it, and is listed as
`retired`; --retire names more such years (from a listing of the published
prefix), and every retired year is rewritten on each build so it keeps the
current schema. The build writes to a hidden directory beside OUT_DIR and replaces OUT_DIR
only once every check has passed. Struct fields are sorted, so the schema does not depend on the
order rows arrive in.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import tempfile
from collections import Counter
from datetime import timezone
from pathlib import Path
from urllib.parse import urljoin

import sys

import duckdb
import pyarrow as pa
import pyarrow.parquet as pq
import stac_geoparquet.arrow as sga

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pgc import index_file  # noqa: E402

BASE = "https://pgc-opendata-dems.s3.us-west-2.amazonaws.com/"


def load_listing(path):
    rows = duckdb.sql(f"select key, size, etag from read_parquet('{path}')").fetchall()
    return {k: (s, e) for k, s, e in rows}


def drop_null_proj_geometry(item):
    # stac-geoparquet cannot encode a null proj:geometry, which s2s042 strip
    # items carry at item level and on some assets. A null field and an absent
    # one mean the same, so drop it.
    for obj in (item["properties"], *item["assets"].values()):
        if "proj:geometry" in obj and obj["proj:geometry"] is None:
            del obj["proj:geometry"]
    return item


def json_default(v):
    """Timestamps from stac_table_to_items, back to the RFC 3339 form PGC writes."""
    if hasattr(v, "isoformat"):
        return v.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if v.microsecond == 0 \
            else v.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
    raise TypeError(f"cannot serialise {type(v)}")


MAX_MISSING = int(os.environ.get("PGC_MAX_MISSING_ASSETS", "20"))
RESOLVED = Counter()  # relative asset hrefs made absolute, for the summary


def enrich(item, listing, missing):
    drop_null_proj_geometry(item)
    self_href = next((ln["href"] for ln in item.get("links", []) if ln.get("rel") == "self"), "")
    for key, asset in item["assets"].items():
        href = asset.get("href", "")
        if href and "://" not in href:
            # A few of PGC's s2s041 items give their assets as ./<file>,
            # relative to the item JSON. Read from this index those would
            # resolve against our bucket, so they are made absolute against
            # the item's self link: the same file, named in full.
            if not self_href.startswith(BASE):
                missing.append(f"{item['id']}:{key}:{href} (relative, no absolute self link)")
                continue
            href = asset["href"] = urljoin(self_href, href)
            RESOLVED["assets"] += 1
        obj = listing.get(href[len(BASE):]) if href.startswith(BASE) else None
        if obj is None:
            missing.append(f"{item['id']}:{key}:{href}")
            continue
        size, etag = obj
        asset["file:size"] = size
        if "-" not in etag and len(etag) == 32:
            asset["file:checksum"] = "d50110" + etag
    ext = "https://stac-extensions.github.io/file/v2.1.0/schema.json"
    if ext not in item.setdefault("stac_extensions", []):
        item["stac_extensions"].append(ext)
    return item


def old_items(index: Path, drop: set[str]):
    """The rows of a published index as items, minus the cells in drop.

    stac-geoparquet's own inverse (stac_table_to_items) turns each row back
    into the item dict it was written from, already enriched. A field absent
    from an item comes back as null, which writes the same parquet value.
    """
    for f in sorted(index.glob("**/*.parquet")):
        for item in sga.stac_table_to_items(pq.read_table(f)):
            props = item["properties"]
            if drop is None or (props.get("pgc:geocell") or props.get("pgc:supertile")) not in drop:
                yield drop_null_proj_geometry(item)


def canonical_type(t):
    if pa.types.is_struct(t):
        return pa.struct(sorted((pa.field(f.name, canonical_type(f.type), f.nullable) for f in t),
                                key=lambda f: f.name))
    if pa.types.is_large_list(t):
        return pa.large_list(canonical_type(t.value_type))
    if pa.types.is_list(t):
        return pa.list_(canonical_type(t.value_type))
    return t


def canonical(schema):
    return pa.schema(sorted((pa.field(f.name, canonical_type(f.type), f.nullable) for f in schema),
                            key=lambda f: f.name), metadata=schema.metadata)


def same_rows(a: Path, b: Path) -> bool:
    """Whether two partitions hold the same rows with the same schema."""
    if str(pq.read_schema(a).remove_metadata()) != str(pq.read_schema(b).remove_metadata()):
        return False
    con = duckdb.connect()
    con.execute("INSTALL spatial; LOAD spatial")
    cols = [r[0] for r in con.execute(f"DESCRIBE SELECT * FROM read_parquet('{a}')").fetchall()]
    sel = ", ".join(f'ST_AsWKB("{c}")' if c == "geometry" else f'"{c}"' for c in cols)
    n = con.execute(f"SELECT (SELECT count(*) FROM read_parquet('{a}')) = "
                    f"(SELECT count(*) FROM read_parquet('{b}'))").fetchone()[0]
    if not n:
        return False
    diff = con.execute(f"""SELECT count(*) FROM (
        (SELECT {sel} FROM read_parquet('{a}') EXCEPT ALL SELECT {sel} FROM read_parquet('{b}'))
        UNION ALL
        (SELECT {sel} FROM read_parquet('{b}') EXCEPT ALL SELECT {sel} FROM read_parquet('{a}')))""").fetchone()[0]
    return diff == 0


def schemas_differ(out: Path, parts: dict) -> bool:
    """Whether the partitions under out disagree on their Arrow schema."""
    schemas = {str(pq.read_schema(out / index_file(p)).remove_metadata()) for p in parts}
    return len(schemas) > 1


def new_items(items_dir: Path):
    for shard in sorted(items_dir.glob("*.ndjson")):
        for line in sorted(shard.read_text().splitlines()):
            if line.strip():
                yield shard.stem, json.loads(line)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("items", type=Path)
    ap.add_argument("listing", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("summary", type=Path)
    ap.add_argument("--by-year", action="store_true")
    ap.add_argument("--update-from", type=Path,
                    help="a published index: keep its rows except those of --cells")
    ap.add_argument("--retire", default="",
                    help="comma-separated partitions (year=YYYY) published but no longer holding "
                         "rows: each is written empty, with the index schema")
    ap.add_argument("--cells", default="",
                    help="comma-separated cells whose rows ITEMS_DIR replaces (with --update-from)")
    a = ap.parse_args()
    listing = load_listing(a.listing)
    drop = {c for c in a.cells.split(",") if c}
    if a.update_from:
        src, dst = a.update_from.resolve(), a.out.resolve()
        if src == dst or src in dst.parents or dst in src.parents:
            raise SystemExit("--update-from and OUT_DIR must not overlap")
        if not any(src.glob("**/*.parquet")):
            raise SystemExit(f"--update-from {src} holds no index files")
        old_parts = {str(f.relative_to(src).parent) if f.parent != src else "all"
                     for f in src.glob("**/*.parquet")}
    # Build beside OUT_DIR and swap it in only at the end, so a refused or
    # failed build leaves the previous index in place.
    bad = [p for p in a.retire.split(",") if p and not re.fullmatch(r"year=\d{4}", p)]
    if bad:
        raise SystemExit(f"--retire takes year=YYYY partitions only, not {bad}")
    final_out = a.out
    out_r, cwd = final_out.resolve(), Path.cwd().resolve()
    if out_r == cwd or out_r in cwd.parents or out_r.parent == out_r:
        raise SystemExit(f"OUT_DIR {final_out} is the working directory, one of its parents or a "
                         "root: it is replaced wholesale, so give a directory of its own")
    for inp in (a.items, a.listing, a.summary):
        r = inp.resolve()
        if r == out_r or out_r in r.parents or r in out_r.parents:
            raise SystemExit(f"OUT_DIR {final_out} overlaps {inp}: it is replaced wholesale")
    # Symlinks anywhere under the inputs are refused: a linked directory is
    # skipped by the globs, so its rows would silently go missing.
    linked = [f for f in [*a.items.iterdir(), *((a.update_from.rglob("*"))
                          if a.update_from else [])] if f.is_symlink()]
    if linked or a.listing.is_symlink():
        raise SystemExit(f"symlinked input files are refused: {linked[:3] or [a.listing]}")
    sr = a.summary.resolve()
    for inp in (a.items, a.listing, *( [a.update_from] if a.update_from else [])):
        r = inp.resolve()
        if sr == r or r in sr.parents:
            raise SystemExit(f"SUMMARY {a.summary} is, or is inside, the input {inp}")
    if a.summary.is_dir() or a.summary.is_symlink():
        raise SystemExit(f"SUMMARY {a.summary} is a directory or a symlink")
    a.summary.parent.mkdir(parents=True, exist_ok=True)
    final_out.parent.mkdir(parents=True, exist_ok=True)
    # A hidden directory of this run's own: no other path is ever removed,
    # and the uploaders skip hidden paths if a failed run leaves it behind.
    a.out = Path(tempfile.mkdtemp(prefix=f".{final_out.name}-", dir=final_out.parent))
    a.listing_map, a.drop, a.old_parts = listing, drop, old_parts if a.update_from else set()
    try:
        build(a, final_out)
    finally:
        if a.out.exists():
            shutil.rmtree(a.out)


def build(a, final_out: Path) -> None:
    listing, drop, old_parts = a.listing_map, a.drop, a.old_parts
    ids, missing = set(), []
    counts = Counter()
    tally = Counter()
    published = ""
    a.summary.parent.mkdir(parents=True, exist_ok=True)

    touched = set()  # partitions that gain a new item or lose an old one
    new_keys = set()  # the item JSON keys read, from each item's self link

    def part_of(props):
        dt = props["datetime"]
        return f"year={(dt if isinstance(dt, str) else json_default(dt))[:4]}" if a.by_year else "all"

    def stream():
        for cell, item in new_items(a.items):
            props = item["properties"]
            got = props.get("pgc:geocell") or props.get("pgc:supertile")
            if got != cell:
                raise SystemExit(f"{item['id']}: cell {got!r} but it sits in {cell}/")
            if a.update_from and cell not in drop:
                raise SystemExit(f"{cell}: items given for a cell not named in --cells")
            touched.add(part_of(item["properties"]))
            self_href = next((l["href"] for l in item.get("links", []) if l.get("rel") == "self"), "")
            key = self_href.removeprefix(BASE)
            parts = key.split("/")
            if len(parts) != 6 or parts[4] != cell:
                raise SystemExit(f"{item['id']}: self link {self_href!r} is not under cell {cell}")
            if key in new_keys:
                raise SystemExit(f"{item['id']}: self link {self_href!r} repeats")
            new_keys.add(key)
            yield enrich(item, listing, missing)
        if a.update_from:
            for item in old_items(a.update_from, None):
                props = item["properties"]
                if (props.get("pgc:geocell") or props.get("pgc:supertile")) in drop:
                    touched.add(part_of(props))
                else:
                    # A kept row's missing files count against the same limit
                    # as a full build's, so updates cannot pile them up.
                    for key, asset in item["assets"].items():
                        if asset.get("href") and asset.get("file:size") is None:
                            missing.append(f"{item['id']}:{key}:{asset['href']} (kept)")
                    yield item

    with tempfile.TemporaryDirectory(dir=a.summary.parent) as td:
        tmp = Path(td)
        rows_by_part: dict[str, list] = {}
        for item in stream():
            if item["id"] in ids:
                raise SystemExit(f"duplicate item id {item['id']}")
            ids.add(item["id"])
            props = item["properties"]
            cell = props.get("pgc:geocell") or props.get("pgc:supertile")
            part = part_of(props)
            rows_by_part.setdefault(part, []).append(
                (cell, item["id"], json.dumps(item, separators=(",", ":"), default=json_default)))
            counts[part] += 1
            pub = props.get("published") or ""
            published = max(published, pub if isinstance(pub, str) else json_default(pub))
            for asset in item["assets"].values():
                if asset.get("file:size"):
                    tally["files"] += 1
                    tally["bytes"] += asset["file:size"]
                    if asset.get("file:checksum"):
                        tally["with_checksum"] += 1
                        tally["checksum_bytes"] += asset["file:size"]
        # Completeness: every item JSON the listing names, in every cell this
        # build reads, is in the index, and nothing else is.
        want = {k for k in listing if k.endswith(".json") and len(k.split("/")) == 6
                and (not a.update_from or k.split("/")[4] in drop)}
        if want != new_keys:
            raise SystemExit("items read differ from the listing's item JSONs: "
                             f"listed, not read {sorted(want - new_keys)[:3]}; "
                             f"read, not listed {sorted(new_keys - want)[:3]}")
        # PGC's items name a few files the bucket does not hold (404). Such an
        # asset keeps the publisher's href, gets no file:size, and is listed in
        # the summary. More than a handful means a stale or partial listing.
        if len(missing) > MAX_MISSING:
            raise SystemExit(f"{len(missing)} asset hrefs not in the listing, e.g. {missing[:5]}")
        for m in missing:
            print(f"warning: asset not in the bucket: {m}")
        # One order for a full build and an update: by cell, then id.
        for part, rows in rows_by_part.items():
            rows.sort()
            (tmp / f"{part}.ndjson").write_text("".join(r[2] + "\n" for r in rows))
        del rows_by_part
        files = sorted(tmp.glob("*.ndjson"))
        schema = sga.InferredSchema()
        schema.update_from_json(files)
        # Inference follows the order fields first appear in, which an update
        # changes. Sorting every struct's fields makes the schema, and so the
        # bytes, independent of row order.
        arrow_schema = canonical(schema.inner)
        def write_all(keep: bool) -> dict:
            parts = {}
            for f in files:
                part = f.stem
                dst = a.out / index_file(part)
                dst.parent.mkdir(parents=True, exist_ok=True)
                old = a.update_from / dst.relative_to(a.out) if a.update_from else None
                if keep and old is not None and part not in touched and old.exists():
                    # Same rows as published: keep the published bytes, so the
                    # sync uploads only partitions whose rows changed.
                    shutil.copyfile(old, dst)
                else:
                    reader = sga.parse_stac_ndjson_to_arrow(f, schema=arrow_schema)
                    sga.to_parquet(reader, dst, compression="zstd")
                    if keep and old is not None and old.exists() and same_rows(old, dst):
                        # A changed cell that left this year's rows as they
                        # were: keep the published bytes.
                        shutil.copyfile(old, dst)
                        touched.discard(part)
                    elif a.update_from:
                        touched.add(part)
                rows = pq.ParquetFile(dst).metadata.num_rows
                if rows != counts[part]:
                    raise SystemExit(f"{dst}: {rows} rows, expected {counts[part]}")
                parts[part] = {"rows": rows, "size": dst.stat().st_size,
                               "sha256": hashlib.sha256(dst.read_bytes()).hexdigest()}
            return parts

        parts = write_all(keep=True)
        # A kept partition must still read as one table with the rewritten
        # ones. If the new rows brought a field the old schema lacked, the
        # kept partitions are rewritten too (and so uploaded again).
        if a.update_from and schemas_differ(a.out, parts):
            print("the update changed the index schema: rewriting every partition")
            parts = write_all(keep=False)
            if schemas_differ(a.out, parts):
                raise SystemExit("partitions disagree on their schema after a full rewrite")
    # A year whose last row went: an empty partition with the same schema
    # replaces the published file, so the published glob stops reading the
    # old rows. Its catalog item goes; the empty object stays in the bucket.
    retired = []
    gone = old_parts | {p for p in a.retire.split(",") if p}
    if a.by_year and gone - set(parts):
        template = pq.read_schema(a.out / index_file(next(iter(parts))))
        for part in sorted(gone - set(parts)):
            dst = a.out / index_file(part)
            dst.parent.mkdir(parents=True, exist_ok=True)
            pq.write_table(template.empty_table(), dst, compression="zstd")
            retired.append(part)
    total = sum(p["rows"] for p in parts.values())
    on_disk = duckdb.connect().execute(
        f"select count(*) from read_parquet('{a.out}/**/*.parquet', hive_partitioning = false)").fetchone()[0]
    if total != len(ids) or on_disk != len(ids):
        raise SystemExit(f"partitions hold {total} ({on_disk} on disk) rows of {len(ids)} items")
    summary = {"rows": len(ids), "partitions": parts, "newest_published": published[:10],
               "assets": dict(tally), "relative_hrefs_resolved": RESOLVED["assets"],
               "missing_assets": sorted(missing)}
    summary["retired"] = retired
    if a.update_from:
        summary["touched"] = sorted(touched & set(parts))
    # Install: the summary first (to a temporary file), then swap the index
    # in, keeping the previous one until the new one is in place.
    fd, tmp = tempfile.mkstemp(prefix=f".{a.summary.name}-", dir=a.summary.parent)
    tmp_summary = Path(tmp)
    try:
        with os.fdopen(fd, "w") as fh:
            fh.write(json.dumps(summary, indent=1, sort_keys=True) + "\n")
        previous = None
        if final_out.exists():
            previous = Path(tempfile.mkdtemp(prefix=f".{final_out.name}-previous-", dir=final_out.parent))
            previous.rmdir()
            final_out.rename(previous)
        try:
            a.out.rename(final_out)
            os.replace(tmp_summary, a.summary)
        except OSError:
            if final_out.exists() and not a.out.exists():
                final_out.rename(a.out)  # the new index; main() removes it
            if previous is not None:
                previous.rename(final_out)
            raise
    finally:
        tmp_summary.unlink(missing_ok=True)
    if previous is not None:
        shutil.rmtree(previous)
    print(final_out, len(ids), "rows,", len(parts), "partitions")


if __name__ == "__main__":
    main()
