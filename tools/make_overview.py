#!/usr/bin/env python3
"""Build a mosaic version's overview COG: shaded relief tinted by elevation.

Usage: make_overview.py VRT_URL OUT.tif WORK_DIR [--res 640] [--zmax 3500]

WORK_DIR keeps the downsampled DEM (dem.tif), the slow step, so a rerun with
another ramp reuses it. Delete it to read the VRT again.

VRT_URL is the publisher's own mosaic VRT, for example
https://pgc-opendata-dems.s3.us-west-2.amazonaws.com/arcticdem/mosaics/v4.1/32m_dem_tiles.vrt.
Its sources are /vsis3 paths, read anonymously in us-west-2. GDAL reads the
32 m tiles' internal overview levels when it downsamples, so the build never
touches full-resolution pixels.

Steps, all with GDAL:
1. Downsample the DEM to RES metres in its polar stereographic CRS.
2. Hillshade it (multidirectional), and colour it with a cividis-like ramp.
3. Multiply the two, add an alpha band from the DEM's nodata.
4. Warp to Web Mercator at zoom 6 (2445.98 m), clipped to +-85.0511 deg, and
   write an 8-bit RGBA COG with internal overviews (DEFLATE, lossless) and
   per-band statistics.
"""
import argparse
import os
import subprocess
from pathlib import Path

import numpy as np
from osgeo import gdal

gdal.UseExceptions()
ZOOM6 = 2445.984905125


def run(*cmd):
    subprocess.run(cmd, check=True)


def ramp(zmax: float) -> str:
    # A neutral, colour-blind-safe ramp (after matplotlib's cividis): dark blue
    # at sea level, grey in the middle, yellow at zmax. Heights are metres above
    # the WGS84 ellipsoid, as the DEM stores them. No green, so ice is not read
    # as vegetation.
    stops = [(-100, (0, 34, 78)), (0, (0, 34, 78)), (0.25, (65, 77, 107)),
             (0.5, (124, 123, 120)), (0.75, (188, 175, 111)), (1.0, (253, 234, 69))]
    lines = []
    for z, rgb in stops:
        h = z if z <= 0 else z * zmax
        lines.append(f"{h} {rgb[0]} {rgb[1]} {rgb[2]}")
    lines.append("nv 0 0 0")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("vrt")
    ap.add_argument("out", type=Path)
    ap.add_argument("work", type=Path)
    ap.add_argument("--res", type=float, default=640.0)
    ap.add_argument("--zmax", type=float, default=3500.0)
    a = ap.parse_args()
    for k, v in {"AWS_NO_SIGN_REQUEST": "YES", "AWS_REGION": "us-west-2",
                 "GDAL_DISABLE_READDIR_ON_OPEN": "EMPTY_DIR", "GDAL_HTTP_MAX_RETRY": "8",
                 "GDAL_HTTP_RETRY_DELAY": "2", "GDAL_CACHEMAX": "2048"}.items():
        os.environ.setdefault(k, v)
    os.environ.pop("AWS_PROFILE", None)
    vrt = "/vsicurl/" + a.vrt if a.vrt.startswith("http") else a.vrt
    a.work.mkdir(parents=True, exist_ok=True)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    t = a.work
    dem = t / "dem.tif"
    if not dem.exists():
        run("gdalwarp", "-q", "-overwrite", "-r", "average", "-tr", str(a.res), str(a.res),
            "-tap", "-dstnodata", "-9999", "-co", "COMPRESS=DEFLATE", "-co", "TILED=YES",
            "-co", "BIGTIFF=IF_SAFER", vrt, str(t / "dem.part.tif"))
        (t / "dem.part.tif").rename(dem)
    shade = t / "shade.tif"
    run("gdaldem", "hillshade", "-q", "-multidirectional", "-z", "2", "-compute_edges",
        str(dem), str(shade))
    (t / "ramp.txt").write_text(ramp(a.zmax))
    tint = t / "tint.tif"
    run("gdaldem", "color-relief", "-q", str(dem), str(t / "ramp.txt"), str(tint))
    d = gdal.Open(str(dem))
    z = d.GetRasterBand(1).ReadAsArray()
    valid = z != -9999
    del z
    sds = gdal.Open(str(shade))
    s = sds.GetRasterBand(1).ReadAsArray().astype(np.float32)
    sds = None
    # Soften the shading so flat ice sheets keep their tint.
    f = 0.45 + 0.55 * (s / 255.0)
    del s
    rgba = t / "rgba.tif"
    drv = gdal.GetDriverByName("GTiff")
    o = drv.Create(str(rgba), d.RasterXSize, d.RasterYSize, 4, gdal.GDT_Byte,
                   ["COMPRESS=DEFLATE", "TILED=YES", "BIGTIFF=IF_SAFER"])
    o.SetGeoTransform(d.GetGeoTransform())
    o.SetProjection(d.GetProjection())
    ti = gdal.Open(str(tint))
    for b in range(3):
        c = ti.GetRasterBand(b + 1).ReadAsArray().astype(np.float32) * f
        c[~valid] = 0
        o.GetRasterBand(b + 1).WriteArray(np.clip(c, 0, 255).astype(np.uint8))
    o.GetRasterBand(4).WriteArray(np.where(valid, 255, 0).astype(np.uint8))
    for b, ci in enumerate((gdal.GCI_RedBand, gdal.GCI_GreenBand, gdal.GCI_BlueBand,
                            gdal.GCI_AlphaBand)):
        o.GetRasterBand(b + 1).SetColorInterpretation(ci)
    o = None
    merc = t / "merc.tif"
    lat = 85.0511287798066
    run("gdalwarp", "-q", "-overwrite", "-t_srs", "EPSG:3857", "-tr", str(ZOOM6), str(ZOOM6),
        "-tap", "-r", "bilinear", "-te_srs", "EPSG:4326",
        "-te", "-180", "-" + str(lat), "180", str(lat), "-wo", "SOURCE_EXTRA=50",
        "-co", "COMPRESS=DEFLATE", "-co", "TILED=YES", "-co", "BIGTIFF=IF_SAFER",
        str(rgba), str(merc))
    # Crop to the rows and columns that hold data.
    run("gdal_translate", "-q", "-of", "COG", "-co", "COMPRESS=DEFLATE",
        "-co", "PREDICTOR=2", "-co", "OVERVIEW_RESAMPLING=AVERAGE", "-co", "BIGTIFF=NO",
        "-co", "STATISTICS=YES",
        *crop_window(merc), str(merc), str(a.out))
    print(a.out, a.out.stat().st_size)


def crop_window(path):
    ds = gdal.Open(str(path))
    alpha = ds.GetRasterBand(4).ReadAsArray()
    rows = np.flatnonzero(alpha.any(axis=1))
    cols = np.flatnonzero(alpha.any(axis=0))
    if len(cols) and cols[0] < 2 and cols[-1] > ds.RasterXSize - 3:
        c0, c1 = 0, ds.RasterXSize  # data across the antimeridian: keep full width
    else:
        c0, c1 = int(cols[0]), int(cols[-1]) + 1
    return ["-srcwin", str(c0), str(int(rows[0])), str(c1 - c0), str(int(rows[-1]) + 1 - int(rows[0]))]


if __name__ == "__main__":
    main()
