#!/usr/bin/env python3
"""Render each collection's thumbnail.png with a running chiitiler server.

Adapted from the portolan-thumbnails skill (render_one.sh, buildstyle.py and
frame.py). It frames the collection bbox (or, for the mosaic resolutions named
in tools/pgc.py THUMB_FOCUS, one region of it) to 3:2 in Web Mercator and draws the
collection's overview COG, which every default style shows at the full
extent, over the Esri World Light Gray canvas. chiitiler reads no COG, so GDAL
cuts the overview to the frame as one PNG, which a local HTTP server hands to
chiitiler as an image source (raster tiles would leave seams). It then runs
the skill's Gate 1: a probe with no basemap must differ from a blank render
and be at least 15% larger. Only a render that passes replaces the thumbnail;
otherwise the previous image stays and the script exits 3. Gate 2, looking at
the image, stays a person's or an agent's job.

Start chiitiler first (the skill's start_server.sh flags are stale):

    CHIITILER_PORT=13601 CHIITILER_PROCESSES=0 CHIITILER_CACHE_METHOD=none \\
        npx tsx src/main.ts

    python3 tools/render_thumbnail.py <data_dir> [--port 13601] [COLLECTION_ID ...]
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import math
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CATALOG = ROOT / "catalog"
BASEMAP = ("https://services.arcgisonline.com/ArcGIS/rest/services/Canvas/"
           "World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}")
R = 6378137.0
sys.path.insert(0, str(ROOT / "tools"))
from pgc import THUMB_FOCUS  # noqa: E402


def mx(lon: float) -> float:
    return math.radians(lon) * R


def my(lat: float) -> float:
    lat = max(min(lat, 85.05112878), -85.05112878)
    return R * math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))


def inv_mx(x: float) -> float:
    return math.degrees(x / R)


def inv_my(y: float) -> float:
    return math.degrees(2 * math.atan(math.exp(y / R)) - math.pi / 2)


def frame(w: float, s: float, e: float, n: float, target=1.5, margin=0.05, max_context=2.5):
    """The skill's frame.py: margin, then grow the short axis toward 3:2."""
    x0, x1, y0, y1 = mx(w), mx(e), my(s), my(n)
    dx, dy = (x1 - x0) * margin, (y1 - y0) * margin
    x0, x1, y0, y1 = x0 - dx, x1 + dx, y0 - dy, y1 + dy
    width, height = x1 - x0, y1 - y0
    if width / height < target:
        pad = (min(height * target, width * max_context) - width) / 2
        x0, x1 = x0 - pad, x1 + pad
    elif width / height > target:
        pad = (min(width / target, height * max_context) - height) / 2
        y0, y1 = y0 - pad, y1 + pad
    # As frame.py does: shift a frame that crosses the world edge back
    # inside, keeping its shape; only one wider than the world is clamped.
    half = math.pi * R
    for lo, hi, axis in ((x0, x1, "x"), (y0, y1, "y")):
        if hi - lo > 2 * half:
            lo, hi = -half, half
        elif hi > half:
            lo, hi = lo - (hi - half), half
        elif lo < -half:
            lo, hi = -half, hi - lo - half
        if axis == "x":
            x0, x1 = lo, hi
        else:
            y0, y1 = lo, hi
    return inv_mx(x0), inv_my(y0), inv_mx(x1), inv_my(y1)


def clip(port: int, style: dict, bbox: tuple, size: int) -> bytes:
    q = ",".join(f"{v:.6f}" for v in bbox)
    req = urllib.request.Request(
        f"http://localhost:{port}/clip.png?bbox={q}&size={size}&quality=100",
        data=json.dumps({"style": style}).encode(), method="POST",
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        return r.read()


@contextlib.contextmanager
def serve(directory: Path):
    """A local HTTP server for one directory, for chiitiler to fetch from."""
    import functools
    import http.server
    import threading
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(directory))
    handler.log_message = lambda *a, **k: None
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    try:
        yield f"http://127.0.0.1:{httpd.server_address[1]}"
    finally:
        httpd.shutdown()
        httpd.server_close()


def render(port: int, coll_dir: Path, overview: Path, size: int) -> bool:
    coll = json.loads((coll_dir / "collection.json").read_text())
    focus = THUMB_FOCUS.get(coll["id"])
    bbox = frame(*(focus[1:] if focus else coll["extent"]["spatial"]["bbox"][0]))
    w, s, e, n = bbox
    with tempfile.TemporaryDirectory() as td:
        # The overview, cut to the frame and sized for it, as one PNG that the
        # style draws as an image source. (Raster tiles leave one-pixel seams
        # between tiles at a fractional zoom; one image has no tile edges.)
        cut = Path(td) / "frame.tif"
        subprocess.run(["gdalwarp", "-q", "-overwrite", "-t_srs", "EPSG:3857", "-r", "average",
                        "-te", str(mx(w)), str(my(s)), str(mx(e)), str(my(n)),
                        "-ts", str(size * 2), "0", str(overview), str(cut)], check=True)
        subprocess.run(["gdal_translate", "-q", "-of", "PNG", str(cut), str(Path(td) / "frame.png")],
                       check=True)
        with serve(Path(td)) as base:
            src = {"type": "image", "url": f"{base}/frame.png",
                   "coordinates": [[w, n], [e, n], [e, s], [w, s]]}
            white = {"id": "background", "type": "background",
                     "paint": {"background-color": "#ffffff"}}
            layer = {"id": "overview", "type": "raster", "source": "data"}
            render = {"version": 8, "sources": {"data": src, "basemap": {
                "type": "raster", "tiles": [BASEMAP], "tileSize": 256}},
                "layers": [white, {"id": "basemap", "type": "raster", "source": "basemap",
                                   "paint": {"raster-opacity": 0.55}}, layer]}
            probe = {"version": 8, "sources": {"data": src}, "layers": [white, layer]}
            blank = {"version": 8, "sources": {}, "layers": [white]}
            image = clip(port, render, bbox, size)
            p, b = clip(port, probe, bbox, 256), clip(port, blank, bbox, 256)
    if hashlib.sha256(p).digest() == hashlib.sha256(b).digest() or len(p) < len(b) * 1.15:
        print(f"{coll['id']}: gate1=FAIL probe={len(p)} blank={len(b)}; the previous thumbnail stays")
        return False
    out = coll_dir / "thumbnail.png"
    with tempfile.NamedTemporaryFile(dir=coll_dir, delete=False, suffix=".tmp") as tmp:
        tmp.write(image)
    Path(tmp.name).replace(out)
    print(f"{coll['id']}: gate1=PASS probe={len(p)} blank={len(b)} bytes={len(image)} "
          f"bbox={','.join(f'{v:.4f}' for v in bbox)}")
    return True


GATE_FAILED = 3


def main() -> int:
    sys.path.insert(0, str(ROOT / "tools"))
    from pgc import COLLECTIONS
    ap = argparse.ArgumentParser()
    ap.add_argument("data_dir", type=Path)
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--port", type=int, default=13601)
    ap.add_argument("--size", type=int, default=768)
    a = ap.parse_args()
    ok = True
    for c in COLLECTIONS:
        if a.ids and c["id"] not in a.ids:
            continue
        rel = f"{c['project']}/{c['id']}"
        ok &= render(a.port, CATALOG / rel, a.data_dir / rel / "overview.tif", a.size)
    # 3, not 1: a blank render is an expected outcome (the previous image
    # stays), which a caller tells apart from a crash or a usage error.
    return 0 if ok else GATE_FAILED


if __name__ == "__main__":
    raise SystemExit(main())
