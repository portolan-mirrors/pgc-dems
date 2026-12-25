#!/usr/bin/env python3
"""Build a strip collection's footprint tiles and its strip-density overview COG.

Usage: build_footprints.py INDEX_DIR OUT_DIR WORK_DIR

INDEX_DIR is the collection's built index (year=*/items.parquet). Writes:

- OUT_DIR/footprints.pmtiles: one polygon per strip in layer `strips`, with
  `id`, `year`, `sensor` (the pair's sensor code from `pgc:pairname`, for
  example WV01 or W2W3), `valid_pct` (`pgc:valid_area_percent` x 100) and
  `matchtag` (`pgc:valid_area_matchtag_density`). Zooms 3 to 9.
- OUT_DIR/overview.tif: how many strips cover each pixel, as an 8-bit RGBA
  COG in Web Mercator at zoom 6 (2446 m), coloured with the step ramp in
  DENSITY_STEPS. Transparent where no strip falls.
- WORK_DIR/footprints.json: counts for the docs (per year, per sensor, max
  pixel count).
"""
import json
import math
import re
import subprocess
import sys
from pathlib import Path

import duckdb
ZOOM6 = 2445.984905125
MERC = 20037508.342789244
LAT = 85.0511287798066
# (lower bound of the strip count, colour); also the style's legend.
DENSITY_STEPS = [(1, (255, 255, 204)), (2, (199, 233, 180)), (4, (127, 205, 187)),
                 (8, (65, 182, 196)), (16, (29, 145, 192)), (32, (34, 94, 168)),
                 (64, (12, 44, 132))]


def run(*cmd):
    subprocess.run(cmd, check=True)


def main(index: Path, out: Path, work: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    work.mkdir(parents=True, exist_ok=True)
    seq = work / "footprints.geojsonl"
    con = duckdb.connect()
    con.execute("INSTALL spatial; LOAD spatial; SET geometry_always_xy = true")
    src = f"read_parquet('{index}/year=*/items.parquet')"
    seq.unlink(missing_ok=True)
    con.execute(f"""
        COPY (
          SELECT id, year(datetime)::INT AS year, split_part("pgc:pairname", '_', 1) AS sensor,
                 round("pgc:valid_area_percent" * 100, 1) AS valid_pct,
                 round("pgc:valid_area_matchtag_density", 3) AS matchtag,
                 geometry
          FROM {src} ORDER BY id
        ) TO '{seq}' WITH (FORMAT GDAL, DRIVER 'GeoJSONSeq')
    """)
    stats = {
        "years": dict(con.execute(f"SELECT year(datetime)::VARCHAR, count(*) FROM {src} GROUP BY 1 ORDER BY 1").fetchall()),
        "sensors": dict(con.execute(f"""SELECT split_part("pgc:pairname", '_', 1), count(*) FROM {src}
                                         GROUP BY 1 ORDER BY 2 DESC""").fetchall()),
    }
    pm = out / "footprints.pmtiles"
    run("tippecanoe", "-q", "-f", "-o", str(pm), "-l", "strips", "-Z3", "-z9", "--simplification=4",
        "--drop-densest-as-needed", "--extend-zooms-if-still-dropping",
        "--maximum-tile-bytes=2000000",
        "-P", str(seq))
    # Density overview: rasterize the footprints in Web Mercator and count.
    fgb = work / "footprints-3857.fgb"
    fgb.unlink(missing_ok=True)
    run("ogr2ogr", "-q", "-f", "FlatGeobuf", "-t_srs", "EPSG:3857",
        # Clipping can leave a line or a collection where a footprint touches
        # the clip edge, and REMA footprints carry a zero z: keep any 2D type.
        "-clipsrc", "-180", str(-LAT), "180", str(LAT), "-nlt", "GEOMETRY", "-dim", "XY",
        str(fgb), str(seq))
    # Crop to the footprints' extent, snapped outwards to the zoom-6 grid.
    ext = subprocess.run(["ogrinfo", "-so", "-al", str(fgb)], check=True, capture_output=True,
                         text=True).stdout
    m = re.search(r"Extent: \(([-\d.e]+), ([-\d.e]+)\) - \(([-\d.e]+), ([-\d.e]+)\)", ext)
    x0, y0, x1, y1 = (float(v) for v in m.groups())
    snap = lambda v, up: -MERC + (math.ceil if up else math.floor)((v + MERC) / ZOOM6) * ZOOM6
    te = [snap(x0, False), snap(y0, False), snap(x1, True), snap(y1, True)]
    cnt = work / "count.tif"
    run("gdal_rasterize", "-q", "-add", "-burn", "1", "-init", "0", "-ot", "UInt16",
        "-tr", str(ZOOM6), str(ZOOM6), "-te", *map(str, te),
        "-co", "COMPRESS=DEFLATE", "-co", "TILED=YES", str(fgb), str(cnt))
    info = json.loads(subprocess.run(["gdalinfo", "-json", "-stats", str(cnt)], check=True,
                                     capture_output=True, text=True).stdout)
    stats["max_strips_per_pixel"] = int(info["bands"][0]["maximum"])
    (work / "count.tif.aux.xml").unlink(missing_ok=True)
    # Steps, not a gradient: each colour holds from its bound to just below the next.
    ramp = ["0 0 0 0 0"]
    bounds = [lo for lo, _ in DENSITY_STEPS] + [65536]
    for (lo, rgb), hi in zip(DENSITY_STEPS, bounds[1:]):
        ramp.append(f"{lo} {rgb[0]} {rgb[1]} {rgb[2]} 255")
        ramp.append(f"{hi - 0.001} {rgb[0]} {rgb[1]} {rgb[2]} 255")
    (work / "ramp.txt").write_text("\n".join(ramp) + "\n")
    tmp = work / "rgba.tif"
    run("gdaldem", "color-relief", "-q", "-alpha", "-co", "COMPRESS=DEFLATE", "-co", "TILED=YES",
        str(cnt), str(work / "ramp.txt"), str(tmp))
    run("gdal_translate", "-q", "-of", "COG", "-co", "COMPRESS=DEFLATE", "-co", "PREDICTOR=2",
        "-co", "OVERVIEW_RESAMPLING=NEAREST", "-co", "STATISTICS=YES", str(tmp),
        str(out / "overview.tif"))
    for f in (tmp, cnt, fgb):
        f.unlink()
    (work / "footprints.json").write_text(json.dumps(stats, indent=1) + "\n")
    print(out, stats["max_strips_per_pixel"], pm.stat().st_size)


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))
