#!/usr/bin/env python3
"""Generate every STAC JSON file, style, README and AGENTS.md under catalog/.

Inputs: tools/stats.json (measured by tools/compute_stats.py), the column
schemas in tools/schemas.json (written by tools/compute_stats.py's sibling
step, see tools/sync.py), and the constants in tools/pgc.py and below.

Run it twice: the second run must change nothing.

    python3 tools/make_catalog.py [--without-thumbnail]

Each collection lists catalog/<project>/<collection>/thumbnail.png.
`--without-thumbnail` leaves the asset out, for the first run, whose output
the thumbnail renderer reads.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pgc import (ABOUT, ACK_POLICY, ACK_SERVICES, BUCKET_URL, BY_ID, CITED_VERSION, COLLECTIONS,  # noqa: E402
                 CONTACT, LICENSE_URL, PRODUCTS_GUIDE, PROJECTS, PUBLIC, REMA_PAPER, REPO,
                 S3_BASE, SLUG, STAC_API, STAC_ROOT, THUMB_FOCUS, citation, index_file)
from columns import describe_columns as _describe_columns  # noqa: E402


def describe_columns(c: dict, schema: list) -> list[dict]:
    """tools/columns.py's descriptions, with `assets` listing the measured
    asset keys of this collection."""
    out = _describe_columns(c, schema)
    keys = STATS["collections"][c["id"]]["asset_keys"]
    names = STRIP_ASSETS if c["kind"] == "strips" else MOSAIC_ASSETS
    for col in out:
        if col["name"] == "assets":
            col["description"] = (
                "The item's files, each with `href`, `type`, `roles`, `title`, the alternate `s3` "
                "href, and, where the file is in PGC's bucket, `file:size` and (single-part objects "
                "only) `file:checksum`. In this "
                "collection: " + ", ".join(
                    f"`{k}` ({names[k][1] if c['kind'] == 'strips' else names[k]})"
                    for k in names if k in keys) + ".")
    return out

ROOT = Path(__file__).resolve().parent.parent
CATALOG = ROOT / "catalog"
STATS = json.loads((ROOT / "tools" / "stats.json").read_text())
SCHEMAS = json.loads((ROOT / "tools" / "schemas.json").read_text())
BROWSER = "https://browser.portolan-sdi.org/#/external/"
NO_THUMB = "--without-thumbnail" in sys.argv

EXT = {
    "portolan": "https://schemas.portolan-sdi.org/portolan/v0.3.0/schema.json",
    "contacts": "https://stac-extensions.github.io/contacts/v1.0.0/schema.json",
    "web-map-links": "https://stac-extensions.github.io/web-map-links/v1.3.0/schema.json",
    "table": "https://stac-extensions.github.io/table/v1.2.0/schema.json",
    "partition": "https://schemas.portolan-sdi.org/incubating/partition/v1.0.0/schema.json",
    "file": "https://stac-extensions.github.io/file/v2.1.0/schema.json",
}
PARQUET = "application/vnd.apache.parquet"
COG = "image/tiff; application=geotiff; profile=cloud-optimized"
STYLE_TYPE = "application/vnd.mapbox.style+json"
PMTILES = "application/vnd.pmtiles"
ATTRIBUTION = "DEM(s) created by the Polar Geospatial Center from Vantor imagery."
FAQ_DIFF = ("The DEM strips are extracted from Vantor WorldView-1, WorldView-2 and WorldView-3 "
            "imagery and correspond to specific times and dates, being especially valuable for "
            "time-sensitive analyses. The mosaic tiles are most currently compiled using a "
            "median-style mosaicking method, which provides the median value of elevations from "
            "repeat strip DEMs at each pixel, with filtering applied to remove outliers.")
FAQ_MOSAIC_USE = ("Mosaics are not intended for temporal research and are most valuable for "
                  "visualizations and comprehensive coverage.")
DECADES = ("2000s", "2010s", "2020s", "2030s")
MOSAIC_METHOD = {"v4.1": "median-style", "v3.0": "manual selection", "v2.0": "median-style"}
MOSAIC_RELEASED = {"v4.1": "July 2023", "v3.0": "September 2018", "v2.0": "October 2022"}
S2S042_PUBLISHED = " to ".join(sorted({d for c in COLLECTIONS if c["version"] == "s2s042"
                                       for d in STATS["collections"][c["id"]]["published"]}))


def n(x: int) -> str:
    return f"{x:,}"


def tb(b: int) -> str:
    return f"{b / 1e12:.1f} TB" if b >= 1e12 else f"{b / 1e9:.0f} GB"


def browser(path: str) -> str:
    return BROWSER + f"{PUBLIC}/{path}".removeprefix("https://")


def nav_links(path: str, title: str) -> list[dict]:
    return [
        {"rel": "alternate", "href": browser(path), "type": "text/html",
         "title": f"{title} in the Portolan data browser"},
        {"rel": "vcs", "href": REPO, "type": "text/html", "title": "Source repository"},
        {"rel": "issues", "href": f"{REPO}/issues", "type": "text/html", "title": "Issue tracker"},
        {"rel": "about", "href": ABOUT, "type": "text/html",
         "title": "Hosting page on Source Cooperative"},
    ]


def nav_line(path: str) -> str:
    return (f"[Open in data browser]({browser(path)}) · [Source repository]({REPO}) · "
            f"[Report a problem]({REPO}/issues) · [Hosting repository]({ABOUT})")


CONTACTS = [{
    "name": "Portolan Mirrors", "organization": "Portolan Mirrors",
    "emails": [{"value": CONTACT}],
    "links": [{"rel": "about", "href": ABOUT, "type": "text/html"}],
    "roles": ["host", "maintainer"],
}]


def providers(project: str) -> list[dict]:
    out = [{"name": "Polar Geospatial Center, University of Minnesota",
            "roles": ["producer", "processor", "licensor"], "url": "https://www.pgc.umn.edu",
            "description": "Produced the DEMs with the SETSM software and publishes the COGs, "
                           "the static STAC catalog and the STAC API."}]
    if project == "rema":
        out.append({"name": "Byrd Polar and Climate Research Center, The Ohio State University",
                    "roles": ["producer"], "url": "https://byrd.osu.edu",
                    "description": "REMA partner: PGC's acknowledgement policy credits REMA DEMs "
                                   "to the Byrd Polar and Climate Research Center and PGC."})
    out.append({"name": "Vantor (formerly Maxar)", "roles": ["producer"],
                "url": "https://vantor.com",
                "description": "Collected the WorldView and GeoEye stereo imagery the DEMs are "
                               "extracted from. The publisher's STAC lists it as `maxar`."})
    out.append({"name": "Portolan Mirrors", "roles": ["host"], "url": ABOUT, "email": CONTACT,
                "description": "Maintains this catalog: the item indexes, overviews, footprint "
                               "tiles, STAC metadata and documentation. It hosts no DEM."})
    return out


def file_info(path: Path) -> dict:
    data = path.read_bytes()
    return {"file:size": len(data), "file:checksum": "1220" + hashlib.sha256(data).hexdigest()}


def write_json(path: Path, obj: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n")


def bbox_polygon(b: list[float]) -> dict:
    x0, y0, x1, y1 = b
    return {"type": "Polygon",
            "coordinates": [[[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]]]}


def title_of(c: dict) -> str:
    p = PROJECTS[c["project"]]["title"]
    if c["kind"] == "strips":
        return f"{p} DEM strips, version {c['version']}, {c['res']}"
    return f"{p} DEM mosaic {c['version']}, {c['res']}"


def cpath(c: dict) -> str:
    return f"{c['project']}/{c['id']}"


def glob_of(c: dict) -> str:
    if c["kind"] == "strips":
        return f"{S3_BASE}/{cpath(c)}/index/year=*/items.parquet"
    return f"{S3_BASE}/{cpath(c)}/index/tiles.parquet"


def https_index(c: dict, part: str = "all") -> str:
    if part == "all":
        return f"{PUBLIC}/{cpath(c)}/index/tiles.parquet"
    return f"{PUBLIC}/{cpath(c)}/index/{part}/items.parquet"


def decade(year: str) -> str:
    return year[:3] + "0s"


# ---------------------------------------------------------------- styles

YEAR_COLORS = [(2010, "#fde725"), (2014, "#a0da39"), (2018, "#4ac16d"), (2021, "#1fa187"),
               (2023, "#277f8e"), (2024, "#365c8d"), (2025, "#46327e")]
MATCHTAG_STEPS = [(0.6, "#fee08b"), (0.8, "#d9ef8b"), (0.9, "#91cf60"), (0.95, "#1a9850")]


def strip_styles(c: dict, st: dict) -> dict:
    ov = {"type": "raster", "url": f"cog://{PUBLIC}/{cpath(c)}/overview.tif", "tileSize": 256,
          "maxzoom": 6, "attribution": ATTRIBUTION}
    fp = {"type": "vector", "url": "pmtiles://../footprints.pmtiles", "attribution": ATTRIBUTION}
    years = sorted(int(y) for y in st["footprints"]["years"])
    year_expr: list = ["step", ["get", "year"], "#440154"]
    for y, col in YEAR_COLORS:
        if years[0] < y <= years[-1]:
            year_expr += [y, col]
    q_expr: list = ["step", ["get", "matchtag"], "#d73027"]
    for v, col in MATCHTAG_STEPS:
        q_expr += [v, col]

    def body(name, expr):
        return {"version": 8, "name": name,
                "sources": {"density": ov, "strips": fp},
                "layers": [
                    {"id": "density", "type": "raster", "source": "density", "maxzoom": 7,
                     "paint": {"raster-opacity": 0.9, "raster-resampling": "nearest"}},
                    {"id": "strips", "type": "fill", "source": "strips", "source-layer": "strips",
                     "minzoom": 6,
                     "paint": {"fill-color": expr, "fill-opacity": 0.35,
                               "fill-outline-color": "rgba(0,0,0,0.4)"}},
                ]}
    return {
        "acquisition-year": ("Strip density, then strips by acquisition year",
                             body("Strip density, then strips by acquisition year", year_expr),
                             "Below zoom 7, the overview COG: how many strips cover each 2.4 km "
                             "pixel. From zoom 6, each strip footprint is coloured by the year "
                             "of its stereo pair (`year`)."),
        "matchtag-density": ("Strip density, then strips by match-point density",
                             body("Strip density, then strips by match-point density", q_expr),
                             "Below zoom 7, the strip-density overview. From zoom 6, each strip "
                             "is coloured by `matchtag`, the share of its valid pixels that SETSM "
                             "matched rather than interpolated. PGC recommends filtering on this "
                             "field for the highest quality strips."),
    }


def mosaic_styles(c: dict) -> dict:
    src = {"type": "raster", "url": f"cog://{PUBLIC}/{cpath(c)}/overview.tif", "tileSize": 256,
           "maxzoom": 6, "attribution": ATTRIBUTION}
    return {"shaded-relief": ("Shaded relief tinted by elevation", {
        "version": 8, "name": "Shaded relief tinted by elevation",
        "sources": {"relief": src},
        "layers": [{"id": "relief", "type": "raster", "source": "relief"}],
    }, "The mosaic's overview COG: multidirectional hillshade of the mosaic, tinted by height "
       "above sea level (the DEM's ellipsoid heights minus the EGM96 geoid, for the tint only): "
       "dark blue for the sea (heights up to 0.5 m anywhere, and up to 5 m outside the land "
       "polygons of Natural Earth's 1:10m-scale land and minor islands, to cover sea ice), then on "
       "land from grey khaki through tan and brown to near-white on the highest ground (no green, "
       "so ice is not read as vegetation; stops spaced evenly in log height between the 2nd and "
       "99.5th percentiles of the land heights, so lowlands, hills and ice domes all vary). Needs maplibre-cog-protocol for cog:// sources.")}


# ---------------------------------------------------------------- items

def strip_items(c: dict, st: dict, cdir: Path) -> list[dict]:
    """One item per year partition, grouped in decade subcatalogs."""
    by_dec: dict[str, list] = {}
    for key, p in sorted(st["partitions"].items()):
        year = key.split("=")[1]
        by_dec.setdefault(decade(year), []).append((year, p))
    keep = {d for d in by_dec}
    for d in DECADES:
        if d not in keep and (cdir / d).exists():
            shutil.rmtree(cdir / d)
    child_links = []
    for dec, years in sorted(by_dec.items()):
        ddir = cdir / dec
        keep_items = {f"year-{y}" for y, _ in years}
        for old in ddir.glob("year-*"):
            if old.name not in keep_items:
                shutil.rmtree(old)
        links = []
        for year, p in years:
            iid = f"year-{year}"
            item = {
                "type": "Feature", "stac_version": "1.1.0",
                "stac_extensions": [EXT["file"], EXT["table"]],
                "id": iid, "collection": c["id"], "bbox": p["bbox"],
                "geometry": bbox_polygon(p["bbox"]),
                "properties": {
                    "title": f"{title_of(c)}: strips acquired in {year}",
                    "description": (
                        f"The index partition for {year}: {n(p['rows'])} strip DEM segments "
                        f"whose stereo pair was acquired between {p['start'][:10]} and "
                        f"{p['end'][:10]}. Each row is the publisher's STAC item and links the "
                        "segment's COGs in PGC's bucket. The rows are in OGC:CRS84; the COGs are "
                        f"in {PROJECTS[c['project']]['crs_name']}."),
                    "datetime": None,
                    "start_datetime": p["start"], "end_datetime": p["end"],
                    "updated": p["updated"],
                    "table:row_count": p["rows"],
                    "table:primary_geometry": "geometry",
                    "table:columns": describe_columns(c, SCHEMAS[c["id"]]),
                },
                "links": [
                    {"rel": "root", "href": "../../../../catalog.json", "type": "application/json"},
                    {"rel": "parent", "href": "../catalog.json", "type": "application/json"},
                    {"rel": "collection", "href": "../../collection.json", "type": "application/json"},
                    {"rel": "via", "href": c["upstream_json"], "type": "application/json",
                     "title": f"PGC's {c['api_id']} collection in its static STAC catalog"},
                ],
                "assets": {"data": {
                    "href": f"../../index/year={year}/items.parquet", "type": PARQUET,
                    "roles": ["data"],
                    "title": f"Strip index partition, {year} (STAC-GeoParquet)",
                    "description": f"One row per strip DEM segment acquired in {year}, with the "
                                   "publisher's item fields, the URLs of its files, and their "
                                   "sizes and (where S3 holds them as one part) MD5 checksums.",
                    "file:size": p["file_size"], "file:checksum": p["file_checksum"]}},
            }
            write_json(ddir / iid / f"{iid}.json", item)
            links.append({"rel": "item", "href": f"./{iid}/{iid}.json",
                          "type": "application/geo+json", "title": f"Strips acquired in {year}"})
        rows = sum(p["rows"] for _, p in years)
        desc = (f"The year partitions of the {title_of(c)} index for the {dec}: "
                f"{n(rows)} strips in {len(years)} years. Each item is one year's "
                "STAC-GeoParquet file.")
        sub = {
            "type": "Catalog", "stac_version": "1.1.0", "stac_extensions": [EXT["portolan"]],
            "id": f"{c['id']}-{dec}",
            "title": f"{title_of(c)}: {dec}",
            "description": desc,
            "updated": max([p["updated"] for _, p in years]
                           + [t for k, t in st.get("retired_updated", {}).items()
                              if decade(k.split("=")[1]) == dec]),
            "links": [
                {"rel": "root", "href": "../../../catalog.json", "type": "application/json"},
                {"rel": "parent", "href": "../collection.json", "type": "application/json"},
                {"rel": "describedby", "href": "./README.md", "type": "text/markdown",
                 "title": f"{dec} README"},
                {"rel": "agents", "href": "./AGENTS.md", "type": "text/markdown",
                 "title": f"{dec} agent guide"},
                {"rel": "via", "href": c["upstream_json"], "type": "application/json",
                 "title": f"PGC's {c['api_id']} collection in its static STAC catalog"},
                *links,
            ],
        }
        write_json(ddir / "catalog.json", sub)
        table = "\n".join(f"| {y} | {n(p['rows'])} | `../index/year={y}/items.parquet` |"
                          for y, p in years)
        (ddir / "README.md").write_text(
            f"# {title_of(c)}: {dec}\n\n{desc}\n\n| Year | Strips | Partition |\n|---|---:|---|\n"
            f"{table}\n\nThe [collection README](../README.md) describes the strips and how to "
            "query them.\n")
        (ddir / "AGENTS.md").write_text(
            f"# {title_of(c)}: {dec}, agent guide\n\nThis folder only groups the year items of "
            f"the {dec}. Query all years at once instead of item by item: "
            f"`{glob_of(c)}`, as the [collection agent guide](../AGENTS.md) shows. "
            f"The counts per year, measured from the partitions:\n\n| Year | Strips |\n|---|---:|\n"
            + "\n".join(f"| {y} | {n(p['rows'])} |" for y, p in years) + "\n")
        child_links.append({"rel": "child", "href": f"./{dec}/catalog.json",
                            "type": "application/json", "title": f"Strips acquired in the {dec}"})
    return child_links


def mosaic_data(c: dict, st: dict, cdir: Path) -> dict:
    """A mosaic's index is one file, so it is a collection asset, not an item."""
    if (cdir / "tiles").exists():
        shutil.rmtree(cdir / "tiles")
    p = st["partitions"]["all"]
    return {"href": "./index/tiles.parquet", "type": PARQUET, "roles": ["data"],
            "title": "Tile index (STAC-GeoParquet)",
            "description": "One row per mosaic tile, with the publisher's item fields, the URLs of "
                           "its files, and their sizes and (where S3 holds them as one part) MD5 "
                           "checksums.",
            "file:size": p["file_size"], "file:checksum": p["file_checksum"]}


# ---------------------------------------------------------------- collections

def coll_description(c: dict, st: dict) -> str:
    proj = PROJECTS[c["project"]]
    a = st["assets"]
    if c["kind"] == "strips":
        what = (f"An index of the {n(st['rows'])} {proj['title']} strip DEM segments of version "
                f"{c['version']} that PGC has published as open data, one row per segment, as "
                "STAC-GeoParquet. A strip is a 2 m digital surface model extracted from one "
                "stereo pair of Vantor satellite images, so it keeps that pair's acquisition "
                f"date: the strips here run from {st['start'][:10]} to {st['end'][:10]}. ")
    else:
        what = (f"An index of the {n(st['rows'])} tiles of the {proj['title']} DEM mosaic "
                f"{c['version']} at {c['res']}, one row per tile, as STAC-GeoParquet. A mosaic "
                "tile combines many strip DEMs of different dates into one surface "
                f"({MOSAIC_METHOD[c['version']]} method). ")
    if c["project"] == "earthdem":
        what += ("This is only the publicly released part of EarthDEM, around the Great Lakes of "
                 "North America; PGC restricts the rest. ")
    return (what + f"Each row links the files in PGC's public AWS bucket ({n(a['files'])} files, "
            f"{tb(a['bytes'])}); nothing is copied. The index is split into "
            + ("one Hive partition per acquisition year. " if c["kind"] == "strips" else "one file. ")
            + f"Query it at `{glob_of(c)}`. Read [AGENTS.md](AGENTS.md) for the columns and "
            "working queries.")


def make_collection(c: dict) -> dict:
    st = STATS["collections"][c["id"]]
    proj = PROJECTS[c["project"]]
    cdir = CATALOG / cpath(c)
    strips = c["kind"] == "strips"
    styles = strip_styles(c, st) if strips else mosaic_styles(c)
    default = "acquisition-year" if strips else "shaded-relief"
    for old in (cdir / "styles").glob("*.json"):
        if old.stem not in styles:
            old.unlink()
    for key, (_, body, desc) in styles.items():
        write_json(cdir / "styles" / f"{key}.json", {**body, "metadata": {"description": desc}})
    children = strip_items(c, st, cdir) if strips else []
    assets = {} if strips else {"data": mosaic_data(c, st, cdir)}
    if not NO_THUMB:
        thumb = cdir / "thumbnail.png"
        if not thumb.exists():
            raise SystemExit(f"{thumb} is missing: render it, or pass --without-thumbnail")
        assets["thumbnail"] = {
            "href": "./thumbnail.png", "type": "image/png", "roles": ["thumbnail"],
            "title": "Overview of the collection",
            "description": (f"The default style over {THUMB_FOCUS[c['id']][0]}, one part of the "
                            "collection, over a basemap." if c["id"] in THUMB_FOCUS else
                            "The default style at the full extent of the collection, over a basemap."),
            **file_info(thumb)}
    ov = st["overview"]
    if strips:
        ov_title = "Strip density overview (COG, built from the index)"
        ov_desc = ("How many strip footprints cover each pixel, in Web Mercator at zoom 6 "
                   "(2,446 m pixels), as an 8-bit RGBA COG. Colours step at 1, 2, 4, 8, 16, 32 "
                   "and 64 strips; transparent where no strip falls.")
    else:
        ov_title = "Shaded relief overview (COG, built from the 32 m mosaic)"
        ov_desc = ("Hillshade of the mosaic version, tinted by elevation, in Web Mercator at "
                   "zoom 6 (2,446 m pixels), as an 8-bit RGBA COG. Built from the internal "
                   f"overview levels of PGC's {c['version']} 32 m tiles; the same image serves "
                   "the 2, 10 and 32 m collections of this version. Web Mercator stops at 85.05 "
                   "degrees, so the area poleward of it is not shown.")
    assets["overview"] = {"href": "./overview.tif", "type": COG, "roles": ["visual", "overview"],
                          "title": ov_title, "description": ov_desc,
                          "start_datetime": st["start"], "end_datetime": st["end"],
                          "file:size": ov["file_size"], "file:checksum": ov["file_checksum"]}
    if strips:
        fp = st["footprints"]
        assets["footprints"] = {
            "href": "./footprints.pmtiles", "type": PMTILES, "roles": ["visual"],
            "title": "Strip footprints (PMTiles, built from the index)",
            "description": "Vector tiles, layer `strips`, zooms 3 to 9: one polygon per strip with "
                           "`id`, `year`, `sensor`, `valid_pct` and `matchtag`. Dense areas drop "
                           "some footprints at low zooms.",
            "file:size": fp["file_size"], "file:checksum": fp["file_checksum"]}
    for key, (title, _, desc) in styles.items():
        assets[f"style-{key}"] = {
            "href": f"./styles/{key}.json", "type": STYLE_TYPE,
            "roles": ["style", "default"] if key == default else ["style"],
            "title": title, "description": desc,
            **file_info(cdir / "styles" / f"{key}.json")}
    _, doi, own = citation(c)
    links = [
        {"rel": "root", "href": "../../catalog.json", "type": "application/json"},
        {"rel": "parent", "href": "../catalog.json", "type": "application/json"},
        {"rel": "self", "href": f"{PUBLIC}/{cpath(c)}/collection.json", "type": "application/json"},
        {"rel": "describedby", "href": "./README.md", "type": "text/markdown",
         "title": "Collection README"},
        {"rel": "agents", "href": "./AGENTS.md", "type": "text/markdown",
         "title": "Collection agent guide"},
        {"rel": "via", "href": proj["page"], "type": "text/html",
         "title": f"{proj['title']} on the Polar Geospatial Center's site"},
        {"rel": "canonical", "href": c["upstream_json"], "type": "application/json",
         "title": "This collection in the publisher's static STAC catalog"},
        {"rel": "related", "href": f"{STAC_API}/collections/{c['api_id']}", "type": "application/json",
         "title": f"This collection in the publisher's STAC API (id {c['api_id']})"},
        {"rel": "related", "href": PRODUCTS_GUIDE, "type": "text/html",
         "title": "PGC DEM products guide: versions, methods, file and field definitions"},
        {"rel": "license", "href": LICENSE_URL, "type": "text/html",
         "title": "Creative Commons Attribution 4.0 International"},
    ]
    if doi and own:
        links.append({"rel": "cite-as", "href": doi, "type": "text/html",
                      "title": "Dataset citation (Harvard Dataverse)"})
    if strips:
        links.append({"rel": "pmtiles", "href": "./footprints.pmtiles", "type": PMTILES,
                      "title": "Strip footprints", "pmtiles:layers": ["strips"]})
    links += nav_links(f"{cpath(c)}/collection.json", title_of(c))
    links += children
    keys = ([{"name": "year", "type": "int32",
              "description": "Year of the strip's `datetime`, the acquisition of its stereo pair. "
                             "In the path only; DuckDB adds it with `hive_partitioning = true`."}]
            if strips else [])
    coll = {
        "type": "Collection", "stac_version": "1.1.0",
        "stac_extensions": [EXT["portolan"], EXT["table"], EXT["partition"], EXT["file"],
                            EXT["contacts"], EXT["web-map-links"]],
        "id": c["id"], "title": title_of(c),
        "description": coll_description(c, st),
        "license": "CC-BY-4.0",
        "keywords": [proj["title"], "DEM", "DSM", "elevation", "stereo photogrammetry", "SETSM",
                     "strips" if strips else "mosaic", "COG", "STAC", "GeoParquet"]
                    + (["Arctic"] if c["project"] == "arcticdem" else
                       ["Antarctica"] if c["project"] == "rema" else ["Great Lakes"]),
        "providers": providers(c["project"]),
        "contacts": CONTACTS,
        "attribution": ATTRIBUTION,
        "extent": {"spatial": {"bbox": [st["bbox"]]},
                   "temporal": {"interval": [[st["start"], st["end"]]]}},
        "updated": st["synced"],
        "pgc:source_published": st["newest_published"],
        "gsd": int(c["res"].rstrip("m")),
        "partition:scheme": "hive",
        "partition:strategy": "attribute",
        "partition:keys": keys,
        "partition:file_count": len(st["partitions"]) + len(st.get("retired", [])),
        "partition:glob": glob_of(c),
        "table:row_count": st["rows"],
        "table:primary_geometry": "geometry",
        "table:columns": describe_columns(c, SCHEMAS[c["id"]]),
        "item_assets": {"data": {"type": PARQUET, "roles": ["data"],
                                 "title": "Index partition (STAC-GeoParquet)"}},
        "assets": assets,
        "links": links,
    }
    if not strips:
        # One file: not partitioned.
        for k in [k for k in coll if k.startswith("partition:")]:
            del coll[k]
        coll["stac_extensions"].remove(EXT["partition"])
        coll["stac_extensions"].remove(EXT["web-map-links"])
        del coll["item_assets"]
    write_json(cdir / "collection.json", coll)
    (cdir / "README.md").write_text(coll_readme(c, coll, st, styles))
    (cdir / "AGENTS.md").write_text(coll_agents(c, st))
    return coll


# ---------------------------------------------------------------- catalogs

def make_project(project: str, colls: list[dict]) -> dict:
    proj = PROJECTS[project]
    pdir = CATALOG / project
    mine = [c for c in COLLECTIONS if c["project"] == project]
    kinds = [k for k in ("strips", "mosaics") if any(c["kind"] == k for c in mine)]
    desc = {
        "arcticdem": ("ArcticDEM: 2 m digital surface models of all land north of 60 degrees "
                      "north, including Greenland, Alaska (2007 to May 2022) and Kamchatka, from "
                      "the Polar Geospatial Center. Time-stamped strips, and mosaics at 2, 10 and "
                      "32 m."),
        "rema": ("REMA, the Reference Elevation Model of Antarctica: 2 m digital surface models of "
                 "98% of the Antarctic continental landmass and subantarctic islands, from the "
                 "Byrd Polar and Climate Research Center and the Polar Geospatial Center. "
                 "Time-stamped strips, and mosaics at 2, 10 and 32 m."),
        "earthdem": ("EarthDEM: 2 m strip digital surface models between about 60 degrees north "
                     "and 60 degrees south, from the Polar Geospatial Center. Only the publicly "
                     "released strips, around the Great Lakes of North America, are here; PGC "
                     "restricts the rest to eligible US federal users."),
    }[project]
    cat = {
        "type": "Catalog", "stac_version": "1.1.0", "stac_extensions": [EXT["portolan"]],
        "id": f"{SLUG}-{project}",
        "title": proj["title"], "description": desc + " Read [AGENTS.md](AGENTS.md) first.",
        "updated": max(STATS["collections"][c["id"]]["synced"] for c in mine),
        "links": [
            {"rel": "root", "href": "../catalog.json", "type": "application/json"},
            {"rel": "parent", "href": "../catalog.json", "type": "application/json"},
            {"rel": "describedby", "href": "./README.md", "type": "text/markdown",
             "title": f"{proj['title']} README"},
            {"rel": "agents", "href": "./AGENTS.md", "type": "text/markdown",
             "title": f"{proj['title']} agent guide"},
            {"rel": "via", "href": proj["page"], "type": "text/html",
             "title": f"{proj['title']} on the Polar Geospatial Center's site"},
            {"rel": "canonical", "href": f"{BUCKET_URL}/{project}.json", "type": "application/json",
             "title": f"{proj['title']} in the publisher's static STAC catalog"},
            *nav_links(f"{project}/catalog.json", proj["title"]),
            *[{"rel": "child", "href": f"./{c['id']}/collection.json", "type": "application/json",
               "title": title_of(c)} for c in mine],
        ],
    }
    write_json(pdir / "catalog.json", cat)
    rows = ["| Collection | Holds | Period | Linked data |", "|---|---|---|---|"]
    for c in mine:
        st = STATS["collections"][c["id"]]
        unit = "strips" if c["kind"] == "strips" else "tiles"
        rows.append(f"| [{title_of(c)}]({c['id']}/README.md) | {n(st['rows'])} {unit} | "
                    f"{st['start'][:10]} to {st['end'][:10]} | {tb(st['assets']['bytes'])} |")
    readme = f"""# {proj['title']}

{nav_line(f'{project}/catalog.json')}

> Agents and scripts: read [AGENTS.md](AGENTS.md) first.

{desc}

{"\n".join(rows)}

See the [catalog README](../README.md#strips-and-mosaics) for how strips, mosaics, versions and
resolutions relate, and for the licence and how the catalog stays current. The sections below hold
what all {proj['title']} collections share; each collection README adds what is its own.

## Uses and limits

{uses_and_limits(kinds)}

## Checksums

Each asset whose file is in PGC's bucket carries `file:size`, from a listing of the bucket (a
collection README lists any asset href that names no object). Where S3 holds the
object as a single part, its ETag is the MD5 of the bytes, so the asset also carries that MD5 as
`file:checksum` (multihash prefix `d50110`). Multipart objects have no digest from S3, and PGC's
STAC carries none, so they have only `file:size`: hashing them would mean reading every multipart
file. Each collection README gives its share.

## Columns

The indexes follow [stac-geoparquet](https://github.com/stac-utils/stac-geoparquet): one row per
publisher item, with its properties as top-level columns, `assets` as a struct (one field per
asset key) and `links` as a list of structs. Values are as PGC wrote them, plus `file:size` on each
asset whose file is in the bucket and `file:checksum` where that file is a single-part object. The same descriptions are in each collection's `table:columns`.

{"\n\n".join(f"### {k.capitalize()}\n\n" + column_reference(k, [c for c in mine if c['kind'] == k]) for k in kinds)}

## Licence and citation

{licence_section(project, mine)}

## Provenance

`tools/list_bucket.py` lists PGC's bucket (key, size, ETag). `tools/fetch_items.py` reads every
item JSON of PGC's static STAC, one geocell or supertile catalog at a time, and
`tools/build_index.py` converts them with
[stac-geoparquet](https://github.com/stac-utils/stac-geoparquet), adding `file:size` and
`file:checksum` from the listing. Two other changes: a `null` `proj:geometry` is dropped
(stac-geoparquet cannot encode it), and an asset href written relative to its item JSON (`./<file>`)
is made absolute against the item's `self` link, so it still names PGC's file. The build fails if
the items read differ from the item JSONs in the listing, if an id repeats, if more than 20 asset
hrefs are not objects in the bucket, or if the partitions do not add up to the items read. The
overviews and footprints are built from the indexes and PGC's own mosaic VRTs by
`tools/make_overview.py` and `tools/build_footprints.py`, in the [source repository]({REPO}).
"""
    (pdir / "README.md").write_text(readme)
    (pdir / "AGENTS.md").write_text(f"""# AGENTS.md: {proj['title']}

The {proj['title']} collections of this catalog. Each one indexes one product of the Polar
Geospatial Center (PGC) as STAC-GeoParquet and links the COGs in PGC's bucket.

| Collection id | Index |
|---|---|
""" + "\n".join(f"| [`{c['id']}`]({c['id']}/AGENTS.md) | `{glob_of(c)}` |" for c in mine) + """

Pick the collection, then read its AGENTS.md. Strips are dated single-pair DEMs for change over
time; mosaics are one seamless surface per version and resolution. Where a project has two strip
releases, they cover different periods: s2s042 adds mostly recent strips and does not replace
s2s041, so query both for a full time series. PGC still serves the older mosaic versions, so they are listed
too.

## Columns that matter

Every index is PGC's STAC items, converted with stac-geoparquet, with `file:size` added to each
asset whose file is in the bucket and `file:checksum` where that file is a single-part object. The DEMs are not copied: open the hrefs in `assets` in PGC's
bucket (`s3://pgc-opendata-dems`, us-west-2, anonymous, CORS open). In DuckDB, `SET s3_region =
'us-west-2'` before reading an s3 glob; no credentials are needed.

- `assets.dem.href` is the DEM COG. `assets.dem."file:size"` is its size in bytes.
  `assets.<key>."file:checksum"` is an MD5 multihash (`d50110` + hex) and is present only for
  files S3 stored as one part (multipart objects have no MD5 to take).
- `geometry` is the footprint in OGC:CRS84. `bbox` is a struct (`xmin`, `ymin`, `xmax`, `ymax`);
  filter on it to skip row groups. Antimeridian footprints are MultiPolygons with a full-width bbox.
- `proj:*` columns describe the DEM grid in the COG's CRS.
- Heights are metres above the WGS84 ellipsoid, not sea level.
- Do not walk PGC's static STAC or list the bucket to find files: an index holds every item of its
  collection as of the last daily sync, which rebuilds any cell PGC changes. A strip year item's
  `updated` is when its partition last changed; a collection's `updated` can be later, when only
  another hosted file such as the overview changed.
""" + "".join({
    "strips": """
### Strips

- `pgc:geocell` names the PGC folder the item sits in (1 by 1 degree geocell of the strip centroid,
  named by its south-west corner).
""" + TIME_NOTE_STRIPS + "\n",
    "mosaics": """
### Mosaics

- `pgc:supertile` names the PGC folder the item sits in (100 by 100 km supertile).
""" + TIME_NOTE_MOSAICS + "\n",
}[k] for k in kinds))
    return cat


S2S042_CLAIMS = "\n".join(
    f"""<!-- Most {c['id']} strips were acquired in 2024 or 2025:
SELECT count(*) FROM read_parquet('{glob_of(c)}', hive_partitioning = false)
HAVING count(*) FILTER (WHERE year(datetime) IN (2024, 2025)) * 2 <= count(*)
-->""" for c in COLLECTIONS if c["version"] == "s2s042")


STRIPS_VS_MOSAICS = f"""## Strips and mosaics

PGC publishes two kinds of DEM. Its [products guide]({PRODUCTS_GUIDE}) explains the difference:
"{FAQ_DIFF}" It adds: "{FAQ_MOSAIC_USE}"

- **Strips** are 2 m only. Each strip DEM segment comes from one stereo pair and has its
  acquisition time, a match-point raster (`matchtag`), a quality bitmask (`mask`), a 10 m
  hillshade and metadata text files. Use them to measure change between dates. The guide says
  strips are not registered to altimetry (no ground control).
- **Mosaics** are tiles built from the whole stack of strips. They come at 2 m (50 by 50 km
  subtiles) and at 10 m and 32 m (100 by 100 km tiles), with rasters of the median absolute
  deviation, the count of contributing DEMs and the date range of each pixel (from v4.1 and
  REMA v2.0). Mosaics are registered and edited (water flattening, blunder filtering); see the
  guide's methodology section.

### Versions

| Product | Version | PGC's release | Method | In this catalog |
|---|---|---|---|---|
| Strips, all projects | s2s042 | Not in the products guide yet; every item's `published` date is {S2S042_PUBLISHED} | Not described yet | ArcticDEM, REMA |
| Strips, all projects | s2s041 | October 2022 | Data mask included, not applied; improved scene merging | ArcticDEM, REMA, EarthDEM |
| ArcticDEM mosaic | v4.1 | July 2023 | Median-style | 2, 10, 32 m |
| ArcticDEM mosaic | v3.0 | September 2018 | Manual selection | 2, 10, 32 m |
| REMA mosaic | v2.0 | October 2022 | Median-style | 2, 10, 32 m |

The guide says: "Current DEM strips supercede all previous versions." It was written before
s2s042, a new release in PGC's bucket and STAC that the guide does not yet describe. Most of its
strips were acquired in 2024 and 2025 (see each strip collection's partitions), so it adds recent
strips rather than reprocessing s2s041, and both are mirrored. PGC still serves ArcticDEM mosaic
v3.0 beside v4.1, so both are mirrored too.
{S2S042_CLAIMS}"""


def make_root(projects: list[dict]) -> None:
    total = sum(STATS["collections"][c["id"]]["assets"]["bytes"] for c in COLLECTIONS)
    files = sum(STATS["collections"][c["id"]]["assets"]["files"] for c in COLLECTIONS)
    desc = (f"A Portolan catalog of the Polar Geospatial Center's open digital elevation models: "
            "ArcticDEM, REMA (Antarctica) and the public part of EarthDEM. It covers "
            f"{len(COLLECTIONS)} collections, every one in PGC's STAC: 2 m time-stamped strip DEMs and "
            f"seamless mosaics at 2, 10 and 32 m. The {n(files)} files ({tb(total)}) stay in PGC's AWS bucket. This catalog "
            "adds STAC-GeoParquet indexes of PGC's own STAC items, overviews, strip footprints and "
            "documentation. Read [AGENTS.md](AGENTS.md) before you query.")
    root = {
        "type": "Catalog", "stac_version": "1.1.0",
        "stac_extensions": [EXT["portolan"], EXT["contacts"]],
        "id": SLUG, "title": "PGC open DEMs: ArcticDEM, REMA and EarthDEM",
        "description": desc,
        "keywords": ["DEM", "DSM", "elevation", "Arctic", "Antarctica", "ArcticDEM", "REMA",
                     "EarthDEM", "Polar Geospatial Center"],
        "contacts": CONTACTS,
        "updated": STATS["synced"],
        "links": [
            {"rel": "root", "href": "./catalog.json", "type": "application/json",
             "title": "PGC open DEMs"},
            {"rel": "self", "href": f"{PUBLIC}/catalog.json", "type": "application/json",
             "title": "PGC open DEMs"},
            {"rel": "describedby", "href": "./README.md", "type": "text/markdown",
             "title": "Catalog README"},
            {"rel": "agents", "href": "./AGENTS.md", "type": "text/markdown",
             "title": "Catalog agent guide"},
            {"rel": "icon", "href": "./_assets/icon.png", "type": "image/png",
             "title": "Catalog icon"},
            {"rel": "via", "href": "https://www.pgc.umn.edu/data/", "type": "text/html",
             "title": "Polar Geospatial Center data"},
            {"rel": "canonical", "href": STAC_ROOT, "type": "application/json",
             "title": "The publisher's static STAC catalog"},
            {"rel": "license", "href": LICENSE_URL, "type": "text/html",
             "title": "Creative Commons Attribution 4.0 International"},
            *nav_links("catalog.json", "PGC open DEMs"),
            *[{"rel": "child", "href": f"./{p['id'].removeprefix(SLUG + '-')}/catalog.json",
               "type": "application/json", "title": p["title"]} for p in projects],
        ],
    }
    write_json(CATALOG / "catalog.json", root)
    (CATALOG / "README.md").write_text(root_readme(desc))
    (CATALOG / "AGENTS.md").write_text(root_agents())


def root_agents() -> str:
    rows = "\n".join(
        f"| [`{c['id']}`]({cpath(c)}/AGENTS.md) | {c['kind']} | {c['version']} | {c['res']} | "
        f"{n(STATS['collections'][c['id']]['rows'])} | `{glob_of(c)}` |" for c in COLLECTIONS)
    m = BY_ID["arcticdem-mosaics-v4-1-32m"]
    sx = BY_ID["arcticdem-strips-s2s041-2m"]
    join = f"""WITH m AS (SELECT DISTINCT unnest("pgc:pairname_ids") AS pair
           FROM read_parquet('{https_index(m)}')),
     s AS (SELECT DISTINCT "pgc:pairname" AS pair
           FROM read_parquet('{glob_of(sx)}', hive_partitioning = false))"""
    return f"""# AGENTS.md: PGC open DEMs (ArcticDEM, REMA, EarthDEM)

Guidance for agents and scripts. Every number here is measured from the published indexes by
`tools/compute_stats.py`, and every query below runs in CI against the published files.

## What this catalog holds

The root is <{PUBLIC}/catalog.json>. It indexes the {len(COLLECTIONS)} collections of the Polar
Geospatial Center's STAC (<{STAC_ROOT}>): one row per publisher STAC item, as STAC-GeoParquet.
The DEM COGs are not copied; each row's `assets` link them in PGC's public bucket
(`s3://pgc-opendata-dems`, us-west-2, anonymous reads, CORS open).

| Collection | Kind | Version | Resolution | Rows | Index |
|---|---|---|---|---:|---|
{rows}

Strips are dated DEMs from one stereo pair each: use them for change over time. Mosaics are one
seamless surface per version and resolution: use them for terrain. A project's two strip releases
cover different periods (s2s042 adds mostly recent strips), so query both for a full record.

## How to read it

DuckDB reads the indexes directly. Over s3, set the region; no credentials are needed:

```sql
INSTALL httpfs; LOAD httpfs;
SET s3_region = 'us-west-2';
SELECT count(*) AS strips, min(datetime) AS first, max(datetime) AS last
FROM read_parquet('{glob_of(sx)}', hive_partitioning = true);
```

Each collection's AGENTS.md has recipes for what that release, resolution and project is used
for; the [ArcticDEM s2s041](arcticdem/arcticdem-strips-s2s041-2m/AGENTS.md) guide has a quality
filter and the [REMA 32 m](rema/rema-mosaics-v2-0-32m/AGENTS.md) guide a point query. To read an elevation, take `assets.dem.href` from a row and open the COG with GDAL or
rasterio. It is in its project's CRS (polar stereographic for ArcticDEM and REMA, the strip's UTM
zone for EarthDEM), so transform your point first.

## Join keys

A mosaic tile's `pgc:pairname_ids` (a list) names the stereo pairs whose strips built it; a strip's
`pgc:pairname` names its pair. Neither side is unique: a pair yields several strip segments, and a
pair feeds several tiles. Most pairs named by ArcticDEM mosaic v4.1 have strips in s2s041:

```sql
INSTALL httpfs; LOAD httpfs;
SET s3_region = 'us-west-2';
{join}
SELECT count(*) AS mosaic_pairs, count(*) FILTER (WHERE pair IN (SELECT pair FROM s)) AS with_strips
FROM m;
```

<!-- Most pairs named by ArcticDEM mosaic v4.1 have strips in s2s041:
INSTALL httpfs; LOAD httpfs;
SET s3_region = 'us-west-2';
{join}
SELECT count(*) FROM m HAVING count(*) FILTER (WHERE pair IN (SELECT pair FROM s)) * 2 <= count(*)
-->

Mosaic versions of one project and resolution share a tile grid, so `pgc:tile` joins their tiles
(the [ArcticDEM v3.0 2 m](arcticdem/arcticdem-mosaics-v3-0-2m/AGENTS.md) guide compares v3.0
with v4.1 that way), and `pgc:supertile` names the same 100 by 100 km cell at every mosaic
resolution of a project. Aggregates compare across collections too, for example strip counts by
`year` in the [ArcticDEM s2s042](arcticdem/arcticdem-strips-s2s042-2m/AGENTS.md) guide. Rows of
different releases or resolutions are different products, not duplicates.

## Quirks that produce silently wrong answers

- Heights are metres above the WGS84 ellipsoid, not above sea level.
- The COGs are in polar stereographic CRSs (ArcticDEM EPSG:3413, REMA EPSG:3031), and EarthDEM in
  UTM; the index geometries are in OGC:CRS84. Sample a COG at a lon/lat only after transforming it.
- A footprint that crosses the antimeridian is a MultiPolygon split at 180 degrees, and its `bbox`
  spans -180 to 180: a bbox filter alone selects it everywhere along its latitude band.
- `file:checksum` exists only for files S3 stored as one part. Most large COGs have none, and a
  missing checksum is not a missing file.
- Collection ids here use a hyphen where PGC's STAC API ids have a dot
  (`arcticdem-mosaics-v4-1-2m` is PGC's `arcticdem-mosaics-v4.1-2m`). The `collection` column
  keeps PGC's id.
- Strip partitions are by the year of `datetime`; with `hive_partitioning = true` DuckDB adds a
  `year` column. Mosaic indexes are one file, `index/tiles.parquet`.

## Structure

Assets and structural links resolve relative to the object that carries them. Strip collections
group their year items in decade subcatalogs (`2010s/year-2015/year-2015.json`); each item's `data`
asset is that year's partition.
"""


# ---------------------------------------------------------------- docs

def schema_gaps(c: dict, st: dict) -> str:
    """The columns some rows leave empty: the schema facts of this collection
    that the shared reference cannot give."""
    rows = st["rows"]
    gaps = [(k, v) for k, v in st["non_null"].items() if v < rows]
    if not gaps:
        return f"Every column has a value in all {n(rows)} rows."
    lst = ", ".join(f"`{k}` ({'none' if v == 0 else n(v)})" for k, v in gaps)
    return (f"Every column has a value in all {n(rows)} rows except these, with the rows that "
            f"have one: {lst}.")


def column_reference(kind: str, colls: list[dict]) -> str:
    """The column descriptions for one kind, once per project. Types are per
    collection (its README's schema table), as some differ between releases."""
    seen: dict[str, str] = {}
    for c in colls:
        for col in describe_columns(c, SCHEMAS[c["id"]]):
            if col["name"] != "assets":
                seen.setdefault(col["name"], col["description"])
    rows = ["| Column | Description |", "|---|---|",
            "| `assets` | The item's files, each with `href`, `type`, `roles`, `title`, the alternate "
            "`s3` href, and, where the file is in PGC's bucket, `file:size` and (single-part "
            "objects only) `file:checksum`. Which asset keys a row has depends on the release and "
            "resolution: each collection README lists its own, with a count where only some rows have one. |"]
    rows += [f"| `{k}` | {d} |" for k, d in sorted(seen.items())]
    if kind == "strips":
        rows.append("| `year` | Hive partition key, from the path: the year of "
                    "`datetime`. DuckDB adds it with `hive_partitioning = true`. |")
    return "\n".join(rows)


def partition_table(c: dict, st: dict) -> str:
    rows = ["| Partition | Rows | First | Last | File |", "|---|---:|---|---|---|"]
    for key, p in sorted(st["partitions"].items()):
        name = "all tiles" if key == "all" else key
        rows.append(f"| {name} | {n(p['rows'])} | {p['start'][:10]} | {p['end'][:10]} | "
                    f"[{index_file(key).rsplit('/', 1)[-1]}]({https_index(c, key)}) ({p['file_size'] / 1e6:.1f} MB) |")
    retired = st.get("retired", [])
    if retired:
        rows.append(f"\n{', '.join(retired)} held strips in an earlier sync and hold none now. "
                    "Their files stay in the bucket, empty, so the glob still matches them but "
                    "reads no rows from them.")
    return "\n".join(rows)


def sql(text: str) -> str:
    return "```sql\n" + text.strip() + "\n```"


HEAD = "INSTALL httpfs; LOAD httpfs;\nSET s3_region = 'us-west-2';\n"
SPATIAL = "INSTALL httpfs; LOAD httpfs; INSTALL spatial; LOAD spatial;\nSET s3_region = 'us-west-2';\n"


def queries(c: dict, st: dict) -> str:
    """One set of recipes per collection, each answering a question that
    fits what that release, resolution and project is used for."""
    g = glob_of(c)
    lon, lat = POINTS[c["project"]]
    cid = c["id"]
    point = ("The tiles that cover a point, with the URL of each DEM COG:\n\n" + sql(
        SPATIAL + f"""SELECT id, "pgc:num_components" AS pairs, assets.dem.href AS dem
FROM read_parquet('{g}')
WHERE ST_Intersects(geometry, ST_Point({lon}, {lat}));"""))
    if c["kind"] == "strips":
        y = max(k.split("=")[1] for k in st["partitions"])
        best = (f"The best strips of {y} by match-point density, with the URL of each DEM COG and its "
                "size:\n\n" + sql(f"""INSTALL httpfs; LOAD httpfs;
SELECT id, datetime, "pgc:valid_area_matchtag_density" AS matchtag,
       assets.dem.href AS dem, assets.dem."file:size" AS bytes
FROM read_parquet('{https_index(c, f"year={y}")}')
WHERE "pgc:valid_area_percent" > 0.9
ORDER BY matchtag DESC LIMIT 5;"""))
    if cid == "arcticdem-strips-s2s042-2m":
        old = glob_of(BY_ID["arcticdem-strips-s2s041-2m"])
        return ("How this release adds to s2s041, year by year (a join across the two strip "
                "collections):\n\n" + sql(HEAD + f"""WITH new AS (SELECT year, count(*) AS s2s042 FROM read_parquet('{g}', hive_partitioning = true) GROUP BY year),
     old AS (SELECT year, count(*) AS s2s041 FROM read_parquet('{old}', hive_partitioning = true) GROUP BY year)
SELECT year, coalesce(s2s041, 0) AS s2s041, s2s042
FROM new LEFT JOIN old USING (year) ORDER BY year DESC LIMIT 5;"""))
    if cid == "rema-strips-s2s042-2m":
        return ("Strips per sensor code in the last two years, from the id: a single satellite "
                "(`WV01`, `WV02`, `WV03`, `GE01`) for in-track pairs, or a cross-track pair code "
                "such as `W1W2`, counted on its own:\n\n" + sql(
                    HEAD + f"""SELECT split_part(id, '_', 3) AS sensor, year, count(*) AS strips
FROM read_parquet('{g}', hive_partitioning = true)
WHERE year >= {int(y) - 1}
GROUP BY ALL ORDER BY year DESC, strips DESC;"""))
    if cid == "arcticdem-strips-s2s041-2m":
        jlon, jlat = -49.9, 69.17  # Jakobshavn Isbrae (Sermeq Kujalleq), Greenland
        return ("A time series at one point on Jakobshavn Isbrae (Sermeq Kujalleq), the fastest "
                "glacier in Greenland: the five most recent years with strips there, with the count "
                "and the best match-point density of each year (drop the `LIMIT` for every year):\n\n"
                + sql(SPATIAL + f"""SELECT year, count(*) AS strips, max("pgc:valid_area_matchtag_density") AS best_matchtag
FROM read_parquet('{g}', hive_partitioning = true)
WHERE bbox.xmin <= {jlon} AND bbox.xmax >= {jlon} AND bbox.ymin <= {jlat} AND bbox.ymax >= {jlat}
  AND ST_Intersects(geometry, ST_Point({jlon}, {jlat}))
GROUP BY year ORDER BY year DESC LIMIT 5;""") + "\n\n" + best)
    if cid == "rema-strips-s2s041-2m":
        return ("The geocells with the most strips, and the years they span:\n\n" + sql(
            HEAD + f"""SELECT "pgc:geocell" AS geocell, count(*) AS strips, min(year) AS first, max(year) AS last
FROM read_parquet('{g}', hive_partitioning = true)
GROUP BY geocell ORDER BY strips DESC LIMIT 5;"""))
    if cid == "earthdem-strips-s2s041-2m":
        return ("Strips per UTM zone (`proj:code`), the CRS each COG is in:\n\n" + sql(
            HEAD + f"""SELECT "proj:code" AS crs, count(*) AS strips, round(sum(assets.dem."file:size") / 1e9, 1) AS dem_gb
FROM read_parquet('{g}', hive_partitioning = false)
GROUP BY crs ORDER BY strips DESC;""") + "\n\n" + best)
    if cid in ("arcticdem-mosaics-v4-1-2m",):
        return point + ("\n\nThe 2 m subtiles of the supertile at that point, and the size of each "
                        "DEM, to plan a download:\n\n") + sql(SPATIAL + f"""WITH s AS (SELECT "pgc:supertile" AS st FROM read_parquet('{g}')
           WHERE ST_Intersects(geometry, ST_Point({lon}, {lat})) LIMIT 1)
SELECT id, round(assets.dem."file:size" / 1e9, 2) AS dem_gb
FROM read_parquet('{g}') WHERE "pgc:supertile" = (SELECT st FROM s) ORDER BY id;""")
    if cid == "arcticdem-mosaics-v3-0-2m":
        new = glob_of(BY_ID["arcticdem-mosaics-v4-1-2m"])
        return ("v3.0 beside v4.1 for the supertiles around a point: how many unique stereo pairs "
                "each version merged into each subtile (a join on `pgc:tile` across the two mosaic "
                "versions):\n\n" + sql(
                    SPATIAL + f"""WITH old AS (SELECT "pgc:supertile" AS st, "pgc:tile" AS tile, "pgc:num_components" AS v30
                  FROM read_parquet('{g}') WHERE ST_DWithin(geometry, ST_Point({lon}, {lat}), 1)),
     new AS (SELECT "pgc:tile" AS tile, "pgc:num_components" AS v41 FROM read_parquet('{new}'))
SELECT st, tile, v30 AS v30_pairs, v41 AS v41_pairs FROM old LEFT JOIN new USING (tile) ORDER BY tile LIMIT 8;"""))
    if cid == "arcticdem-mosaics-v4-1-10m":
        b = (lon - 5, lat - 2, lon + 5, lat + 2)
        return ("A regional read: the tiles whose footprints meet a box of 10 by 4 degrees around "
                "the point, and the bytes of their DEMs. The `bbox` covering column prefilters; "
                "`ST_Intersects` keeps only real overlaps (a polar or antimeridian tile's bbox can "
                "overlap a box its footprint misses):\n\n" + sql(SPATIAL + f"""SELECT count(*) AS tiles, round(sum(assets.dem."file:size") / 1e9, 2) AS dem_gb
FROM read_parquet('{g}')
WHERE bbox.xmin <= {b[2]} AND bbox.xmax >= {b[0]} AND bbox.ymin <= {b[3]} AND bbox.ymax >= {b[1]}
  AND ST_Intersects(geometry, ST_MakeEnvelope({b[0]}, {b[1]}, {b[2]}, {b[3]}));"""))
    if cid == "arcticdem-mosaics-v3-0-10m":
        return ("The tiles whose newest contributing strip is oldest: where v3.0 is most out of "
                "date, and v4.1 or the strips are the better source:\n\n" + sql(
                    HEAD + f"""SELECT id, end_datetime AS newest_strip, "pgc:num_components" AS pairs
FROM read_parquet('{g}')
ORDER BY end_datetime LIMIT 5;"""))
    if cid == "arcticdem-mosaics-v4-1-32m":
        return ("The whole domain at 32 m: how many tiles and DEM bytes a full download takes, and "
                "the tiles built from the most unique stereo pairs, where the `count` and `mad` rasters say "
                "the most:\n\n" + sql(HEAD + f"""SELECT count(*) AS tiles, round(sum(assets.dem."file:size") / 1e9, 2) AS dem_gb,
       min(start_datetime) AS first_strip, max(end_datetime) AS last_strip
FROM read_parquet('{g}');""") + "\n\n" + sql(HEAD + f"""SELECT id, "pgc:num_components" AS pairs, assets.count.href AS count_cog, assets.mad.href AS mad_cog
FROM read_parquet('{g}')
ORDER BY pairs DESC LIMIT 5;"""))
    if cid == "arcticdem-mosaics-v3-0-32m":
        strips = glob_of(BY_ID["arcticdem-strips-s2s041-2m"])
        return ("Later strips from the same imagery as one tile: unnest the tile's `pgc:pairname_ids` "
                "and find the s2s041 segments of those stereo pairs that meet the tile. s2s041 "
                "(2022) reprocessed the imagery after v3.0 (2018) was built, so these are segments "
                "of the same pairs, not the exact strips v3.0 merged:\n\n" + sql(
                    SPATIAL + f"""WITH t AS (SELECT unnest("pgc:pairname_ids") AS pair, geometry AS tile FROM read_parquet('{g}')
           WHERE ST_Intersects(geometry, ST_Point({lon}, {lat})))
SELECT s.id, s.datetime, s.assets.dem.href AS dem
FROM read_parquet('{strips}', hive_partitioning = false) s
JOIN t ON s."pgc:pairname" = t.pair AND ST_Intersects(s.geometry, t.tile)
ORDER BY s.datetime DESC LIMIT 5;"""))
    if cid == "rema-mosaics-v2-0-2m":
        tlon, tlat = -106.8, -75.5  # Thwaites Glacier
        return ("The 2 m subtiles over Thwaites Glacier, with the date span of the strips merged "
                "into each and the URL of its `mad` raster (median absolute deviation):\n\n" + sql(
                    SPATIAL + f"""SET TimeZone = 'UTC';
SELECT id, start_datetime::DATE AS first_strip, end_datetime::DATE AS last_strip,
       assets.mad.href AS mad_cog
FROM read_parquet('{g}')
WHERE ST_DWithin(geometry, ST_Point({tlon}, {tlat}), 0.5)
ORDER BY id;"""))
    if cid == "rema-mosaics-v2-0-10m":
        return ("How many unique stereo pairs went into each tile, as a histogram: where REMA's "
                "surface rests on few pairs, its `mad` and `count` rasters deserve a look:\n\n" + sql(
                    HEAD + f"""SELECT least(("pgc:num_components" // 25) * 25, 200) AS pairs_from, count(*) AS tiles
FROM read_parquet('{g}')
GROUP BY ALL ORDER BY pairs_from;"""))
    if cid == "rema-mosaics-v2-0-32m":
        return ("The whole continent at 32 m: tiles, DEM bytes and the date span of the strips:\n\n"
                + sql(HEAD + f"""SELECT count(*) AS tiles, round(sum(assets.dem."file:size") / 1e9, 2) AS dem_gb,
       min(start_datetime) AS first_strip, max(end_datetime) AS last_strip
FROM read_parquet('{g}');""") + "\n\n" + point)
    raise SystemExit(f"{cid}: no recipes")


# A point inside each project's coverage, used in the recipes: Summit Station
# on the Greenland ice sheet, and the South Pole region's edge near Mount Vinson.
POINTS = {"arcticdem": (-38.46, 72.58), "rema": (-85.62, -78.52), "earthdem": (-83.0, 42.3)}


def rasterio_recipe(c: dict, st: dict) -> str:
    if not (c["project"] == "rema" and c["res"] == "32m"):
        return ""
    s = STATS.get("rasterio_check", {})
    if not s:
        return ""
    return f"""
### Read an elevation with rasterio

Find the tile that covers a point in the index, then sample its DEM COG in place:

<!-- no-test -->
```python
import duckdb, rasterio
from rasterio.warp import transform

lon, lat = {POINTS['rema'][0]}, {POINTS['rema'][1]}
href = duckdb.sql(f\"\"\"
  INSTALL httpfs; LOAD httpfs; INSTALL spatial; LOAD spatial;
  SELECT assets.dem.href FROM read_parquet('{https_index(c)}')
  WHERE ST_Intersects(geometry, ST_Point({{lon}}, {{lat}}))\"\"\").fetchall()[0][0]
with rasterio.open(href) as src:
    xs, ys = transform("EPSG:4326", src.crs, [lon], [lat])
    print(href, next(src.sample([(xs[0], ys[0])]))[0])
```

Run on {s['date']}, it printed `{s['href']}` and `{s['value']}`: metres above the WGS84 ellipsoid.
"""


NULL_PROJ = ('"proj:code" IS NULL AND "proj:shape" IS NULL AND "proj:transform" IS NULL '
             'AND "proj:bbox" IS NULL')


STRIP_ASSETS = {
    "dem": ("`*_dem.tif`", "32-bit floating point elevation raster. The primary file"),
    "mask": ("`*_bitmask.tif`", "3-bit raster of data quality masks: edge, water and cloud"),
    "matchtag": ("`*_matchtag.tif`", "1 where a pixel came from a stereo match, 0 where interpolated"),
    "hillshade": ("`*_dem_10m_shade.tif`", "8-bit hillshade at 10 m"),
    "hillshade_masked": ("`*_dem_10m_shade_masked.tif`", "The hillshade with the bitmask applied"),
    "metadata": ("`*_mdf.txt`", "Metadata text file"),
    "readme": ("`*_readme.txt`", "File contents and data disclaimer"),
}
MOSAIC_ASSETS = {
    "dem": "32-bit elevation",
    "browse": "10 m hillshade",
    "hillshade": "10 m hillshade",
    "mad": "median absolute deviation of the contributing DEMs",
    "count": "number of contributing DEMs",
    "mindate": "earliest contributing date, in days since 2000-01-01",
    "maxdate": "latest contributing date, in days since 2000-01-01",
    "datamask": "1 where heights come purely from SETSM",
    "metadata": "`*_meta.txt` text file",
}


def strip_asset_rows(st: dict) -> str:
    keys = st["asset_keys"]
    unknown = set(keys) - set(STRIP_ASSETS)
    if unknown:
        raise SystemExit(f"strip asset keys with no description: {sorted(unknown)}")
    rows = max(keys.values())
    return "\n".join(f"| `{k}` | {STRIP_ASSETS[k][0]} | {STRIP_ASSETS[k][1]}"
                     + ("" if keys[k] == rows else f" Only {n(keys[k])} rows have it.") + " |"
                     for k in STRIP_ASSETS if k in keys)


def mosaic_asset_list(st: dict) -> str:
    keys = st["asset_keys"]
    unknown = set(keys) - set(MOSAIC_ASSETS)
    if unknown:
        raise SystemExit(f"mosaic asset keys with no description: {sorted(unknown)}")
    rows = max(keys.values())
    return ", ".join(f"`{k}`" + ("" if keys[k] == rows else f" ({n(keys[k])} rows)")
                     for k in MOSAIC_ASSETS if k in keys)


def null_proj_note(c: dict, st: dict) -> str:
    k = st.get("null_proj_code", 0)
    if not k:
        return ""
    share = "every row" if k == st["rows"] else f"{n(k)} of the {n(st['rows'])} rows"
    e = st.get("null_proj_with_epsg", 0)
    epsg = ""
    if e:
        epsg = (f" {'All' if e == k else n(e)} of them give the CRS in the older `proj:epsg` "
                "field instead.")
    return (f"- In {share}, PGC's item gives `proj:code`, `proj:shape`, `proj:transform` and "
            f"`proj:bbox` as null.{epsg} Read the grid from the COG itself there.\n"
            f"<!-- {n(k)} rows have all four null:\nSELECT count(*) FROM read_parquet('{glob_of(c)}', "
            f"hive_partitioning = false) HAVING count(*) FILTER (WHERE {NULL_PROJ}) <> {k}\n-->"
            + (f"\n<!-- {n(e)} of them have a proj:epsg:\nSELECT count(*) FROM read_parquet('{glob_of(c)}', "
               f"hive_partitioning = false) HAVING count(*) FILTER (WHERE {NULL_PROJ} AND \"proj:epsg\" "
               f"IS NOT NULL) <> {e}\n-->" if e else ""))


def missing_note(st: dict) -> str:
    m = st.get("missing_assets", [])
    if not m:
        return ""
    shown = "\n".join(f"  - <{h}>" for h in m[:10])
    more = f"\n  - and {n(len(m) - 10)} more" if len(m) > 10 else ""
    return (f"- {n(len(m))} asset href{'s' if len(m) > 1 else ''} in PGC's items name "
            f"{'files' if len(m) > 1 else 'a file'} the bucket does not hold (HTTP 404). They keep "
            f"the publisher's href and have no `file:size`:\n{shown}{more}\n")


def cites_for(c: dict) -> str:
    cite_text, _, own = citation(c)
    cites = f"> {cite_text}" if cite_text else ""
    if cite_text and not own:
        cites = (f"PGC's products guide gives no citation for {c['version']}. Its citation for "
                 f"release {CITED_VERSION[(c['project'], c['kind'])]} is below; name {c['version']} "
                 f"where you use it:\n\n" + cites)
    return cites


def licence_section(project: str, mine: list[dict]) -> str:
    """The project's acknowledgement and one citation per release, once."""
    proj = PROJECTS[project]
    ack = proj["acknowledgement"]
    out = [f"CC BY 4.0 ([legal code]({LICENSE_URL})), as PGC's STAC and its "
           f"[products guide]({PRODUCTS_GUIDE}) state. PGC's [acknowledgement policy]({ACK_POLICY}) "
           "requires an acknowledgement in any published work. For these DEMs:", "",
           f"> {ack or ACK_SERVICES}", ""]
    if ack:
        out += ["For any data access through PGC:", "", f"> {ACK_SERVICES}", ""]
    out += [f"For figures, the policy asks for: \"{ATTRIBUTION}\"", ""]
    seen = set()
    for c in mine:
        key = (c["kind"], c["version"])
        if key in seen:
            continue
        seen.add(key)
        out += [f"### Citation: {c['kind']} {c['version']}", "", cites_for(c), ""]
    if project == "rema":
        out += ["### The REMA paper", "", f"> {REMA_PAPER}", ""]
    return "\n".join(out).rstrip()


def coll_readme(c: dict, coll: dict, st: dict, styles: dict) -> str:
    proj = PROJECTS[c["project"]]
    strips = c["kind"] == "strips"
    a = st["assets"]
    product = (f"""Each row is one strip DEM segment: a 2 m digital surface model in metres above the
WGS84 ellipsoid, from one stereo pair of WorldView or GeoEye images. The guide's naming key is
`SETSM_<version>_<sensor>_<date>_<image 1>_<image 2>_<resolution>_<segment>`; ids of strips built
with SETSM's Local Surface Fitting also carry `_lsf` before the segment (`..._2m_lsf_seg1`, where
`pgc:is_lsf` is true). The segments of this collection link these files from `assets`:
<!-- An id has _lsf exactly where pgc:is_lsf is true:
SELECT id FROM read_parquet('{glob_of(c)}', hive_partitioning = false)
WHERE regexp_matches(id, '_lsf_seg[0-9]+$') IS DISTINCT FROM "pgc:is_lsf" LIMIT 1
-->

| Asset | File | What it is (from PGC's guide) |
|---|---|---|
{strip_asset_rows(st)}

Strips are in {proj['crs_name']}. From s2s040 on, the strip DEM rasters are not masked: apply the
`mask` bitmask yourself where you need the quality filter."""
               if strips else
               f"""Each row is one {'50 by 50 km subtile' if c['res'] == '2m' else '100 by 100 km tile'} in {proj['crs_name']}, with heights in metres above the WGS84 ellipsoid.
Ids follow {'`<supertile>_<subtile>_<resolution>_<version>`' if c['res'] == '2m' else '`<supertile>_<resolution>_<version>`'}. Each row links {mosaic_asset_list(st)}
(see `assets` in [collection.json](collection.json) for what each is).""")
    style_lines = "\n".join(f"- **{t}**{' (default)' if i == 0 else ''}"
                            for i, (t, _, d) in enumerate(styles.values())) + (
        "\n\nEach style's description is the `description` of its asset with the `style` role in "
        "[collection.json](collection.json).")
    return f"""# {coll['title']}

{nav_line(f'{cpath(c)}/collection.json')}

> Agents and scripts: read [AGENTS.md](AGENTS.md) first. It has the column quirks and
> queries that were run against the published files.

{coll['description'].split(' Read [AGENTS.md]')[0]}

## What the data is

{product}

{where_it_fits(c)}

## Quickstart

{queries(c, st)}

Open any linked COG with GDAL, rasterio or another COG reader. PGC's bucket allows anonymous
reads, range requests and cross-origin requests from any origin.
{rasterio_recipe(c, st)}
## Checksums

Of the {n(a['files'])} files this collection links ({tb(a['bytes'])}), {n(a['with_checksum'])} carry
an MD5 `file:checksum` ({tb(a['checksum_bytes'])}); the rest are multipart objects with only
`file:size`. The [project README](../README.md#checksums) explains why.

## Visuals

{style_lines}

## Schema

One row per PGC item, in [stac-geoparquet](https://github.com/stac-utils/stac-geoparquet) form,
with {len(SCHEMAS[c['id']])} columns. Their names, types and descriptions are in `table:columns`
of [collection.json](collection.json); the [project README](../README.md#columns) describes them
once for all {c['kind']}. {schema_gaps(c, st)}

## Partitions

{partition_table(c, st)}

## Known limitations

{own_limits(c, st)}

The limits all {c['kind']} share are in the [project README](../README.md#uses-and-limits).

## Provenance

Built from every item JSON under PGC's [static STAC catalog]({c['upstream_json']}) for this
collection ({n(st['rows'])} items; the newest `published` date is {st['newest_published']}), by the
method in the [project README](../README.md#provenance). A [daily job]({REPO}/blob/main/.github/workflows/sync.yml)
rebuilds the cells PGC changes; this collection's index or another file hosted for it (such
as its overview) last changed on {st['synced'][:10]}.

## Licence and citation

CC BY 4.0 ([legal code]({LICENSE_URL})). Acknowledge PGC in any published work with: "{proj['acknowledgement'] or ACK_SERVICES}"
The [project README](../README.md#licence-and-citation) has the rest of PGC's acknowledgement
policy. Cite:

{cites_for(c)}

Contact for this catalog: {CONTACT}.
"""


def where_it_fits(c: dict) -> str:
    """This collection's place among PGC's products, linking the shared overview."""
    if c["kind"] == "strips":
        if c["version"] == "s2s042":
            rel = (f"Release s2s042 is not in PGC's products guide yet; every item's `published` date "
                   f"is {S2S042_PUBLISHED}. It adds mostly recent strips beside s2s041 rather than "
                   "replacing it, so query both for a full record.")
        else:
            rel = ("Release s2s041 dates from October 2022 (data mask included, not applied; improved "
                   "scene merging)." + (" Release s2s042 adds mostly recent strips beside it, so query "
                   "both for a full record." if c["project"] != "earthdem" else ""))
        use = "Strips keep their acquisition date: use them for change over time."
    else:
        rel = (f"Mosaic {c['version']} was released in {MOSAIC_RELEASED[c['version']]} "
               f"({MOSAIC_METHOD[c['version']]} method)."
               + (" PGC still serves it beside v4.1." if c["version"] == "v3.0" else ""))
        use = (f"The {c['res']} tiles are " + ("the full-resolution surface." if c["res"] == "2m"
               else "a reduced-resolution version of the 2 m surface, for regional work."))
    return (f"{rel} {use} How strips, mosaics, versions and resolutions relate is in the "
            "[catalog README](../../README.md#strips-and-mosaics).")


def uses_and_limits(kinds: list[str]) -> str:
    out = []
    if "strips" in kinds:
        out.append("""### Strips

Suitable for:

- Measuring elevation change between dates: glacier thinning, permafrost thaw, landslides, volcanoes.
- Choosing the best-quality strips over an area with `pgc:valid_area_matchtag_density` and
  `pgc:valid_area_percent`, as PGC's guide recommends.
- Fetching only the COGs that cover an area of interest, instead of the whole archive.

Not suitable for:

- Accurate absolute heights without your own registration. The guide says strips are not
  registered to altimetry.""")
    if "mosaics" in kinds:
        out.append(f"""### Mosaics

Suitable for:

- A seamless high-resolution surface for terrain analysis, orthorectification, mapping and
  visualization.
- Judging per-pixel confidence with the `count` and `mad` rasters, where the version has them.
- Fetching only the tiles that cover an area of interest.

Not suitable for:

- Change detection. In PGC's words: \"{FAQ_MOSAIC_USE}\"""")
    out.append("""### Both

- Heights are relative to the WGS84 ellipsoid, not sea level; the guide explains the geoid
  conversion.
- These are surface models, not bare earth: they include ice, snow, vegetation and buildings as
  the satellite saw them, from all seasons.
- Absolute horizontal and vertical accuracy have not been verified, PGC's guide says.
- Footprints that cross the antimeridian are split into two polygons, and their `bbox` then spans
  -180 to 180 degrees of longitude.""")
    return "\n\n".join(out)


def own_limits(c: dict, st: dict) -> str:
    out = []
    if c["project"] == "arcticdem":
        out.append("- Alaska strips acquired from June 2022 on are not public, because of the "
                   "licence of the source imagery (EOCL).")
    if c["project"] == "earthdem":
        out.append("- Only the public Great Lakes subset of EarthDEM is here; PGC restricts the rest "
                   "to eligible US federal users.")
    for note in (null_proj_note(c, st), missing_note(st).rstrip()):
        if note:
            out.append(note)
    if not out:
        out.append(f"- None measured: every asset href in the {n(st['rows'])} rows is an object in "
                   "PGC's bucket, and every row has its projection fields.")
    return "\n".join(out)


TIME_NOTE_STRIPS = ("- `datetime` equals `start_datetime`, the earlier image's acquisition (`end_datetime` is "
                    "the later one's); the date in `id` can be a day earlier. "
                    "`pgc:valid_area_matchtag_density` and `pgc:valid_area_percent` are the quality "
                    "fields PGC recommends filtering on (over land-water edges, use only the matchtag "
                    "density).")
TIME_NOTE_MOSAICS = ("- `start_datetime` and `end_datetime` bound the dates of the contributing strips; "
                     "`pgc:num_components` counts their unique stereo pairs.")


def coll_agents(c: dict, st: dict) -> str:
    strips = c["kind"] == "strips"
    g = glob_of(c)
    y = max(k.split("=")[1] for k in st["partitions"]) if strips else None
    claim = (f"""<!-- Every row's year partition matches the year of its datetime:
SELECT id FROM read_parquet('{g}', hive_partitioning = true) WHERE year <> year(datetime) LIMIT 1
-->
<!-- datetime equals start_datetime in every row:
SELECT id FROM read_parquet('{g}', hive_partitioning = false) WHERE datetime IS DISTINCT FROM start_datetime LIMIT 1
-->""" if strips else f"""<!-- Every row is a {c['res']} tile of version {c['version'][1:]}:
SELECT id FROM read_parquet('{g}') WHERE gsd <> {c['res'].rstrip('m')} OR "pgc:release_version" <> '{c['version'][1:]}' LIMIT 1
-->""")
    keys = ", ".join(f"`{k}`" for k in st["asset_keys"])
    return f"""# AGENTS.md: {title_of(c)}

STAC-GeoParquet index of PGC's `{c['api_id']}` collection, one row per {'strip DEM segment' if strips else 'mosaic tile'}.
The column semantics shared by every {c['kind'][:-1]} collection are in the
[project AGENTS.md](../AGENTS.md#{c['kind']}); read it first. Specific to this one:

- Index: `{g}`{' (add `hive_partitioning = true` for the `year` column)' if strips else ''}; over HTTPS,
  `{https_index(c, f'year={y}' if strips else 'all')}`{' (one year; swap the year)' if strips else ''}.
- {n(st['rows'])} rows, {st['start'][:10]} to {st['end'][:10]}. Asset keys with an href: {keys}.
- The COG CRS is {PROJECTS[c['project']]['crs_name']}; transform your point before sampling.
{null_proj_note(c, st)}

{claim}

## Recipes

{queries(c, st)}
"""


def root_readme(desc: str) -> str:
    rows = ["| Project | Collection | Rows | Period |", "|---|---|---:|---|"]
    for c in COLLECTIONS:
        st = STATS["collections"][c["id"]]
        rows.append(f"| {PROJECTS[c['project']]['title']} | [{title_of(c)}]({cpath(c)}/README.md) | "
                    f"{n(st['rows'])} | {st['start'][:10]} to {st['end'][:10]} |")
    return f"""# PGC open DEMs: ArcticDEM, REMA and EarthDEM

{nav_line('catalog.json')}

> Agents and scripts: read [AGENTS.md](AGENTS.md) first.

{desc.split(' Read [AGENTS.md]')[0]}

{"\n".join(rows)}

{STRIPS_VS_MOSAICS}

### Resolutions

Strips exist at 2 m only. Mosaics come at 2 m (50 by 50 km subtiles) and as reduced-resolution
10 m and 32 m versions (100 by 100 km tiles) of the same surface. PGC also makes 100 m, 500 m and
1 km whole-domain mosaics; they are not in its STAC, so they are not indexed here.

## How this catalog stays current

A daily job compares the ETags of the per-cell STAC catalogs in PGC's bucket with the last sync
and rebuilds only what changed. Each collection's `updated` is when its index or another file hosted for it (such as its overview) last
changed.
See the [source repository's README]({REPO}#how-this-mirror-stays-current).

## Licence and acknowledgement

CC BY 4.0, [legal code]({LICENSE_URL}). PGC's [acknowledgement policy]({ACK_POLICY}) requires these
statements in any published work:

- ArcticDEM: "{PROJECTS['arcticdem']['acknowledgement']}"
- REMA: "{PROJECTS['rema']['acknowledgement']}"
- PGC services, including data access: "{ACK_SERVICES}"

The policy gives no separate statement for EarthDEM. Each collection README has the dataset
citation. For figures: "{ATTRIBUTION}"

## Maintainer

[Portolan Mirrors]({ABOUT}), {CONTACT}. The catalog is built from the [source repository]({REPO}).
Report problems in its [issue tracker]({REPO}/issues).
"""


def main() -> None:
    colls = [make_collection(c) for c in COLLECTIONS]
    projects = [make_project(p, colls) for p in PROJECTS]
    make_root(projects)
    print(f"wrote catalog/ for {len(colls)} collections")


if __name__ == "__main__":
    main()
