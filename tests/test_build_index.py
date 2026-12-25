#!/usr/bin/env python3
"""tools/build_index.py on a small synthetic fixture.

Four strip items in two geocells and two years. The test checks that a full
build writes one partition per year with every row, sizes and single-part
checksums; that a relative asset href is made absolute and a null
proj:geometry dropped; that --update-from with one changed cell gives the
same rows as a full build of the changed input, keeps an untouched
partition byte for byte and names the touched ones, and rewrites every
partition when the new rows add a field; and that the build
fails on a repeated id, on an item filed under the wrong cell, and on more
assets missing from the listing than it tolerates (it records a few).

Needs duckdb, pyarrow and stac-geoparquet. Fails when they are absent, so a
green run always means the build was exercised.

Run: python3 tests/test_build_index.py
"""
from __future__ import annotations

import copy
import json
import shutil
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / "tools" / "build_index.py"
BASE = "https://pgc-opendata-dems.s3.us-west-2.amazonaws.com/"
PREFIX = "arcticdem/strips/s2s042/2m/"

try:
    import duckdb
    import pyarrow as pa
    import pyarrow.parquet as pq
    from stac_geoparquet import arrow as _sga
except ImportError as exc:
    raise SystemExit(f"error  {exc.name} is not installed: pip install duckdb pyarrow stac-geoparquet")
assert _sga.to_parquet  # build_index.py needs it; the import is the check

failures: list[str] = []


def check(ok: bool, what: str) -> None:
    if not ok:
        failures.append(what)
        print(f"error  {what}")


def item(cell: str, n: int, when: str, relative: bool = False) -> dict:
    iid = f"SETSM_s2s042_WV01_{when[:10].replace('-', '')}_A{n}_B{n}_2m_seg1"
    self_href = f"{BASE}{PREFIX}{cell}/{iid}.json"
    lon, lat = -40.0 + n, 70.0
    ring = [[lon, lat], [lon + 0.5, lat], [lon + 0.5, lat + 0.2], [lon, lat + 0.2], [lon, lat]]
    dem = f"./{iid}_dem.tif" if relative else f"{BASE}{PREFIX}{cell}/{iid}_dem.tif"
    return {
        "type": "Feature", "stac_version": "1.1.0", "stac_extensions": [], "id": iid,
        "collection": "arcticdem-strips-s2s042-2m",
        "bbox": [lon, lat, lon + 0.5, lat + 0.2],
        "geometry": {"type": "Polygon", "coordinates": [ring]},
        "properties": {"datetime": when, "published": "2026-12-20T00:00:00Z",
                       "pgc:geocell": cell, "pgc:valid_area_percent": 0.5,
                       "proj:geometry": None},
        "links": [{"rel": "self", "href": self_href, "type": "application/geo+json"}],
        "assets": {
            "dem": {"href": dem, "type": "image/tiff", "roles": ["data"], "proj:geometry": None},
            "readme": {"href": f"{BASE}{PREFIX}{cell}/{iid}_readme.txt", "type": "text/plain",
                       "roles": ["metadata"]},
        },
    }


def write_items(d: Path, items: list[dict]) -> None:
    d.mkdir(parents=True, exist_ok=True)
    for f in d.glob("*.ndjson"):
        f.unlink()
    by: dict[str, list] = {}
    for it in items:
        by.setdefault(it["properties"]["pgc:geocell"], []).append(it)
    for cell, its in by.items():
        (d / f"{cell}.ndjson").write_text("".join(json.dumps(i) + "\n" for i in its))


def write_listing(path: Path, items: list[dict], json_items: list[dict] | None = None) -> None:
    """The bucket listing: each item's asset files, and the item JSON of
    each of json_items (default: the same items)."""
    keys, sizes, etags = [], [], []
    for it in json_items if json_items is not None else items:
        keys.append(it["links"][0]["href"][len(BASE):])
        sizes.append(500)
        etags.append("fedcba9876543210fedcba9876543210")
    for it in items:
        for i, a in enumerate(it["assets"].values()):
            href = a["href"]
            if href.startswith("./"):
                href = it["links"][0]["href"].rsplit("/", 1)[0] + "/" + href[2:]
            keys.append(href[len(BASE):])
            sizes.append(1000 + i)
            # dem: multipart (no checksum); readme: single part.
            etags.append("0123456789abcdef0123456789abcdef-3" if i == 0 else "0123456789abcdef0123456789abcdef")
    pq.write_table(pa.table({"key": keys, "size": sizes, "etag": etags}), path)


def build(*args: object) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(BUILD), *map(str, args)], capture_output=True, text=True)


def rows(index: Path) -> list[tuple]:
    con = duckdb.connect()
    return con.execute(f"""
        SELECT id, "pgc:geocell", datetime, assets.dem.href, assets.dem."file:size",
               assets.readme."file:checksum"
        FROM read_parquet('{index}/**/*.parquet', hive_partitioning = false) ORDER BY id""").fetchall()


with tempfile.TemporaryDirectory() as td:
    t = Path(td)
    base = [item("n70w040", 1, "2020-05-01T10:00:00Z", relative=True),
            item("n70w040", 2, "2021-06-01T10:00:00Z"),
            item("n70w039", 3, "2020-07-01T10:00:00Z"),
            item("n70w039", 4, "2021-08-01T10:00:00Z")]
    write_items(t / "items", base)
    write_listing(t / "listing.parquet", base)
    r = build(t / "items", t / "listing.parquet", t / "A", t / "A.json", "--by-year")
    check(r.returncode == 0, f"full build fails: {r.stderr[-500:]}")
    summary = json.loads((t / "A.json").read_text())
    check(sorted(summary["partitions"]) == ["year=2020", "year=2021"], f"partitions {summary['partitions']}")
    got = rows(t / "A")
    check(len(got) == 4, f"{len(got)} rows, expected 4")
    first = got[0]
    check(first[3] == f"{BASE}{PREFIX}n70w040/{base[0]['id']}_dem.tif",
          f"relative href not made absolute: {first[3]}")
    check(first[4] == 1000, "file:size missing")
    check(first[5] == "d501100123456789abcdef0123456789abcdef", f"single-part checksum {first[5]}")
    dem_type = pq.read_schema(t / "A" / "year=2020" / "items.parquet").field("assets").type.field("dem").type
    check(dem_type.get_field_index("file:checksum") == -1, "a multipart object got a checksum")
    check(summary["assets"]["with_checksum"] == 4 and summary["assets"]["files"] == 8,
          f"tally {summary['assets']}")
    cols = pq.read_schema(t / "A" / "year=2020" / "items.parquet").names
    check("proj:geometry" not in cols, "a null proj:geometry was kept")
    for need in ("stac_version", "assets", "bbox", "geometry"):
        check(need in cols, f"column {need} missing")

    # Update: cell n70w039 changes (item 4 moves to 2020, item 5 is new);
    # year=2021 loses item 4, so both years are touched. Then a second update
    # in which nothing in year=2021 changes.
    changed = [item("n70w039", 3, "2020-07-01T10:00:00Z"),
               item("n70w039", 4, "2020-08-01T10:00:00Z"),
               item("n70w039", 5, "2020-09-01T10:00:00Z")]
    write_items(t / "upd", changed)
    write_listing(t / "upd-listing.parquet", changed)
    r = build(t / "upd", t / "upd-listing.parquet", t / "B", t / "B.json", "--by-year",
              "--update-from", t / "A", "--cells", "n70w039")
    check(r.returncode == 0, f"update fails: {r.stderr[-500:]}")
    full = base[:2] + changed
    write_items(t / "full", full)
    write_listing(t / "full-listing.parquet", full)
    r = build(t / "full", t / "full-listing.parquet", t / "C", t / "C.json", "--by-year")
    check(r.returncode == 0, f"full rebuild fails: {r.stderr[-500:]}")
    check(rows(t / "B") == rows(t / "C"), "the update and the full build differ")
    check(json.loads((t / "B.json").read_text())["touched"] == ["year=2020", "year=2021"],
          "touched partitions wrong")

    changed2 = copy.deepcopy(changed)
    changed2[2]["properties"]["pgc:valid_area_percent"] = 0.9
    write_items(t / "upd2", changed2)
    write_listing(t / "upd2-listing.parquet", changed2)
    r = build(t / "upd2", t / "upd2-listing.parquet", t / "D", t / "D.json", "--by-year",
              "--update-from", t / "B", "--cells", "n70w039")
    check(r.returncode == 0, f"second update fails: {r.stderr[-500:]}")
    check(json.loads((t / "D.json").read_text()).get("touched") == ["year=2020"],
          "a partition with no changed rows was touched")
    check((t / "D/year=2021/items.parquet").read_bytes() == (t / "B/year=2021/items.parquet").read_bytes(),
          "the untouched partition was rewritten")

    # A changed cell with rows in two years, of which only 2021 changes:
    # 2020 keeps its bytes. Then the cell loses its 2021 row, the last of
    # that year: the year is retired as an empty partition.
    cell40 = copy.deepcopy(base[:2])
    cell40[1]["properties"]["pgc:valid_area_percent"] = 0.7
    write_items(t / "upd4", cell40)
    write_listing(t / "upd4-listing.parquet", cell40)
    r = build(t / "upd4", t / "upd4-listing.parquet", t / "J", t / "J.json", "--by-year",
              "--update-from", t / "D", "--cells", "n70w040")
    check(r.returncode == 0, f"two-year cell update fails: {r.stderr[-500:]}")
    check(json.loads((t / "J.json").read_text()).get("touched") == ["year=2021"],
          f"two-year cell: touched {json.loads((t / 'J.json').read_text()).get('touched')}")
    check((t / "J/year=2020/items.parquet").read_bytes() == (t / "D/year=2020/items.parquet").read_bytes(),
          "two-year cell: the unchanged year was rewritten")
    write_items(t / "upd5", cell40[:1])
    write_listing(t / "upd5-listing.parquet", cell40[:1])
    r = build(t / "upd5", t / "upd5-listing.parquet", t / "K", t / "K.json", "--by-year",
              "--update-from", t / "J", "--cells", "n70w040")
    check(r.returncode == 0, f"retiring update fails: {r.stderr[-500:]}")
    k = json.loads((t / "K.json").read_text())
    check(k.get("retired") == ["year=2021"] and "year=2021" not in k["partitions"],
          f"retired {k.get('retired')}, partitions {sorted(k['partitions'])}")
    check(pq.ParquetFile(t / "K/year=2021/items.parquet").metadata.num_rows == 0,
          "the retired partition is not empty")
    check(len(rows(t / "K")) == 4, "the retired year's row is still read")

    # --retire on a full build: a published year with no rows is written empty.
    r = build(t / "items", t / "listing.parquet", t / "R", t / "R.json", "--by-year",
              "--retire", "year=2019,year=2020")
    check(r.returncode == 0 and json.loads((t / "R.json").read_text())["retired"] == ["year=2019"],
          f"--retire: {r.stderr[-300:]}")
    check(pq.ParquetFile(t / "R/year=2019/items.parquet").metadata.num_rows == 0, "--retire wrote rows")
    r = build(t / "items", t / "listing.parquet", t / "R3", t / "R3.json", "--by-year",
              "--retire", "../A/year=2020")
    check(r.returncode != 0 and "year=YYYY" in r.stderr, "a --retire path outside the index was accepted")
    # A refused build leaves the previous index in place.
    before = (t / "R/year=2020/items.parquet").read_bytes()
    write_items(t / "dup0", base + [base[1]])
    r = build(t / "dup0", t / "listing.parquet", t / "R", t / "R2.json", "--by-year")
    check(r.returncode != 0 and (t / "R/year=2020/items.parquet").read_bytes() == before,
          "a refused build removed the previous index")

    # Overlapping or empty --update-from trees are refused.
    r = build(t / "upd5", t / "upd5-listing.parquet", t / "K" / "sub", t / "L.json", "--by-year",
              "--update-from", t / "K", "--cells", "n70w040")
    check(r.returncode != 0 and "overlap" in r.stderr, "an overlapping --update-from was accepted")
    (t / "empty-index").mkdir()
    r = build(t / "upd5", t / "upd5-listing.parquet", t / "M", t / "M.json", "--by-year",
              "--update-from", t / "empty-index", "--cells", "n70w040")
    check(r.returncode != 0 and "no index files" in r.stderr, "an empty --update-from was accepted")

    # A new field in one changed cell: every partition is rewritten, so the
    # partitions still share one schema.
    changed3 = copy.deepcopy(changed2)
    changed3[0]["properties"]["pgc:new_field"] = "x"
    write_items(t / "upd3", changed3)
    write_listing(t / "upd3-listing.parquet", changed3)
    r = build(t / "upd3", t / "upd3-listing.parquet", t / "H", t / "H.json", "--by-year",
              "--update-from", t / "D", "--cells", "n70w039")
    check(r.returncode == 0, f"schema-changing update fails: {r.stderr[-500:]}")
    check(json.loads((t / "H.json").read_text()).get("touched") == ["year=2020", "year=2021"],
          "a schema change did not rewrite every partition")
    check(len({str(pq.read_schema(f).remove_metadata()) for f in (t / "H").glob("*/items.parquet")}) == 1,
          "partitions disagree on their schema")

    # Failures.
    # The same id under a second, listed self link: the duplicate-id check.
    again = copy.deepcopy(base[1])
    again["links"][0]["href"] = again["links"][0]["href"].replace(".json", "_again.json")
    write_items(t / "dup", base + [again])
    write_listing(t / "dup.parquet", base, json_items=base + [again])
    r = build(t / "dup", t / "dup.parquet", t / "E", t / "E.json", "--by-year")
    check(r.returncode != 0 and "duplicate" in r.stderr, f"a repeated id did not fail: {r.stderr[-200:]}")
    # A geocell property that disagrees with the shard, the self link agreeing.
    wrong = copy.deepcopy(base)
    wrong[0]["properties"]["pgc:geocell"] = "n70w039"
    write_items(t / "wrong", base[1:])
    (t / "wrong" / "n70w040.ndjson").write_text(
        "".join(json.dumps(i) + "\n" for i in [wrong[0], base[1]]))
    r = build(t / "wrong", t / "listing.parquet", t / "F", t / "F.json", "--by-year")
    check(r.returncode != 0 and "sits in" in r.stderr, f"an item under the wrong cell did not fail: {r.stderr[-200:]}")
    # A self link under another cell, the property agreeing with the shard.
    stray = copy.deepcopy(base)
    stray[0]["links"][0]["href"] = stray[0]["links"][0]["href"].replace("/n70w040/", "/n70w039/")
    write_items(t / "stray", stray)
    r = build(t / "stray", t / "listing.parquet", t / "F2", t / "F2.json", "--by-year")
    check(r.returncode != 0 and "is not under cell" in r.stderr,
          f"a self link under another cell did not fail: {r.stderr[-200:]}")
    write_listing(t / "short.parquet", base[1:], json_items=base)
    r = build(t / "items", t / "short.parquet", t / "G", t / "G.json", "--by-year")
    check(r.returncode == 0 and len(json.loads((t / "G.json").read_text())["missing_assets"]) == 2,
          "two assets missing from the listing were not tolerated and recorded")
    r = subprocess.run([sys.executable, str(BUILD), t / "items", t / "short.parquet", t / "I",
                        t / "I.json", "--by-year"], capture_output=True, text=True,
                       env={**os.environ, "PGC_MAX_MISSING_ASSETS": "1"})
    check(r.returncode != 0 and "not in the listing" in r.stderr, "too many missing assets did not fail")

    # The index must hold exactly the item JSONs the listing names.
    write_listing(t / "extra.parquet", base, json_items=base + [item("n70w039", 9, "2021-01-01T10:00:00Z")])
    r = build(t / "items", t / "extra.parquet", t / "O", t / "O.json", "--by-year")
    check(r.returncode != 0 and "differ from the listing" in r.stderr, "an unread listed item did not fail")
    write_listing(t / "fewer.parquet", base, json_items=base[1:])
    r = build(t / "items", t / "fewer.parquet", t / "P", t / "P.json", "--by-year")
    check(r.returncode != 0 and "differ from the listing" in r.stderr, "an unlisted item did not fail")
    # Same count per cell, one item substituted: still refused.
    write_listing(t / "swap.parquet", base,
                  json_items=base[:-1] + [item("n70w039", 9, "2021-01-01T10:00:00Z")])
    r = build(t / "items", t / "swap.parquet", t / "S", t / "S.json", "--by-year")
    check(r.returncode != 0 and "differ from the listing" in r.stderr, "a substituted item did not fail")
    # Two rows with one self link (distinct ids) are refused.
    twin = copy.deepcopy(base[1])
    twin["id"] = twin["id"] + "_twin"
    write_items(t / "twin", base + [twin])
    r = build(t / "twin", t / "listing.parquet", t / "U", t / "U.json", "--by-year")
    check(r.returncode != 0 and "repeats" in r.stderr, "a repeated self link was accepted")
    # A symlinked partition directory in the update source is refused.
    shutil.copytree(t / "A", t / "Alink")
    shutil.rmtree(t / "Alink" / "year=2020")
    (t / "Alink" / "year=2020").symlink_to(t / "A" / "year=2020")
    r = build(t / "upd", t / "upd-listing.parquet", t / "V", t / "V.json", "--by-year",
              "--update-from", t / "Alink", "--cells", "n70w039")
    check(r.returncode != 0 and "symlinked" in r.stderr, "a symlinked partition directory was accepted")
    # Symlinked input shards are refused.
    (t / "linked").mkdir()
    (t / "linked" / "n70w040.ndjson").symlink_to(t / "items" / "n70w040.ndjson")
    r = build(t / "linked", t / "listing.parquet", t / "T", t / "T.json", "--by-year")
    check(r.returncode != 0 and "symlinked" in r.stderr, "a symlinked input shard was accepted")
    r = build(t / "items", t / "listing.parquet", t / "Q", t / "items" / "s.json", "--by-year")
    check(r.returncode != 0 and "inside, the input" in r.stderr, "a SUMMARY inside the input was accepted")

    # Missing files in kept rows count against the limit too.
    r = subprocess.run([sys.executable, str(BUILD), t / "upd", t / "upd-listing.parquet", t / "N",
                        t / "N.json", "--by-year", "--update-from", t / "G", "--cells", "n70w039"],
                       capture_output=True, text=True, env={**os.environ, "PGC_MAX_MISSING_ASSETS": "1"})
    check(r.returncode != 0 and "not in the listing" in r.stderr,
          "missing files in kept rows were not counted")

if failures:
    raise SystemExit(f"FAIL: {len(failures)} build_index check(s)")
print("OK: build_index builds, updates by cell, and refuses bad input")
