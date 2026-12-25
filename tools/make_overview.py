#!/usr/bin/env python3
"""Build a mosaic version's overview COG: shaded relief tinted by elevation.

Usage: make_overview.py VRT_URL OUT.tif WORK_DIR [--res 640] [--geoid URL] [--land URL ...]

WORK_DIR keeps the downsampled DEM (dem.tif), the slow step, so a rerun with
another ramp reuses it. Delete it to read the VRT again.

VRT_URL is the publisher's own mosaic VRT, for example
https://pgc-opendata-dems.s3.us-west-2.amazonaws.com/arcticdem/mosaics/v4.1/32m_dem_tiles.vrt.
Its sources are /vsis3 paths, read anonymously in us-west-2. GDAL reads the
32 m tiles' internal overview levels when it downsamples, so the build never
touches full-resolution pixels.

Steps, all with GDAL:
1. Downsample the DEM to RES metres in its polar stereographic CRS.
2. Hillshade it (multidirectional). For the tint only, subtract the EGM96
   geoid (PROJ's us_nga_egm96_15.tif, warped to the DEM grid), so heights are
   above sea level rather than the WGS84 ellipsoid: around Svalbard, Iceland
   and Greenland the sea sits 20 to 60 m above the ellipsoid. Colour those
   heights with a hypsometric ramp (no green) whose five stops are spaced
   evenly in log height between the 2nd and 99.5th percentiles of the land
   pixels. The sea is one dark blue: every pixel up to SEA_TOP, and every
   pixel off Natural Earth's 10 m land and minor islands up to OFFSHORE_TOP
   (sea ice, and open water the DEM puts a little above the geoid).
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
# EGM96 on a 15' grid from the PROJ data CDN, ample for a 640 m tint.
GEOID = "https://cdn.proj.org/us_nga_egm96_15.tif"
# Natural Earth 10 m land and minor islands (public domain), for the sea mask.
LAND = ["/vsizip//vsicurl/https://naciscdn.org/naturalearth/10m/physical/ne_10m_land.zip/ne_10m_land.shp",
        "/vsizip//vsicurl/https://naciscdn.org/naturalearth/10m/physical/ne_10m_minor_islands.zip/"
        "ne_10m_minor_islands.shp"]


def run(*cmd):
    subprocess.run(cmd, check=True)


# A hypsometric ramp with no green, so ice is not read as vegetation. Dark
# blue is the sea only (up to SEA_TOP above the geoid); land starts at a
# grey khaki, then tan, brown and near-white on the highest ground (the ice
# domes). The land ramp used to start at the sea's dark blue and then
# slate, so coastal lowland such as the Yukon-Kuskokwim delta read as water.
# cividis, used before that, varies in lightness only, so under the
# hillshade its upper half read as one flat yellow.
SEA = (0, 34, 78)
# The open sea in the mosaics mostly sits within half a metre of the geoid
# (east of Svalbard and in the Barents Sea, 5th to 75th percentile -0.4 to
# +0.3 m), so every pixel up to 0.5 m is sea. Off the coastline the DEM's
# sea surface can stand higher (multi-year ice north of Ellesmere stands
# a metre or more above it), so off Natural Earth's land every pixel up to
# OFFSHORE_TOP is sea too; ice shelves stand higher and keep the land ramp.
SEA_TOP = 0.5
OFFSHORE_TOP = 5.0
RAMP = [(132, 126, 104), (190, 172, 128), (164, 128, 86), (120, 88, 62), (246, 246, 242)]
# A linear 0 to zmax ramp left all but the ice sheets dark blue (most land
# in the Arctic is below 500 m), and percentile stops painted the ice sheets
# one flat yellow. The stops are spaced evenly in log height from the land's
# 2nd percentile to its 99.5th, so lowlands, hills and ice domes each get a
# share of the ramp.
LOW_Q, HIGH_Q = 0.02, 0.995


def height_stops(z: np.ndarray) -> list[float]:
    """Heights for the five colour stops above sea level (metres above the
    geoid): geometric from the 2nd to the 99.5th percentile of the land
    pixels (above SEA_TOP; the sea mask has already set the sea below it),
    kept strictly increasing."""
    land = z[z > SEA_TOP]
    if not land.size:
        return [1.0, 2.0, 3.0, 4.0, 5.0]
    lo, hi = (max(float(v), 1.0) for v in np.quantile(land, [LOW_Q, HIGH_Q]))
    hi = max(hi, lo * 2)
    hs = [lo * (hi / lo) ** (i / 4) for i in range(5)]
    return [round(h, 1) for h in hs]


def ramp(heights: list[float]) -> str:
    # The sea is one flat colour up to SEA_TOP. Land takes the first land
    # colour from there, so no blue blends into the lowest land.
    lines = [f"-100 {SEA[0]} {SEA[1]} {SEA[2]}", f"{SEA_TOP} {SEA[0]} {SEA[1]} {SEA[2]}",
             f"{SEA_TOP + 0.01:.2f} {RAMP[0][0]} {RAMP[0][1]} {RAMP[0][2]}"]
    for h, rgb in zip(heights, RAMP):
        lines.append(f"{h} {rgb[0]} {rgb[1]} {rgb[2]}")
    lines.append("nv 0 0 0")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("vrt")
    ap.add_argument("out", type=Path)
    ap.add_argument("work", type=Path)
    ap.add_argument("--res", type=float, default=640.0)
    ap.add_argument("--geoid", default=GEOID, help="geoid undulation grid (metres)")
    ap.add_argument("--land", nargs="+", default=LAND, help="land polygons (OGR sources)")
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
    d = gdal.Open(str(dem))
    z = d.GetRasterBand(1).ReadAsArray()
    valid = z != -9999
    ortho = t / "ortho.tif"
    land = land_mask(d, a.land, t)
    sea_level(d, z, valid, land, a.geoid, t, ortho)
    del land
    del z
    od = gdal.Open(str(ortho))
    h = od.GetRasterBand(1).ReadAsArray()
    od = None
    heights = height_stops(h[valid])
    del h
    (t / "ramp.txt").write_text(ramp(heights))
    print("ramp stops (m above the geoid):", heights)
    tint = t / "tint.tif"
    run("gdaldem", "color-relief", "-q", str(ortho), str(t / "ramp.txt"), str(tint))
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


def land_mask(d, sources: list[str], t: Path) -> np.ndarray:
    """True where SOURCES' land polygons cover a pixel of the DEM grid. The
    polygons are clipped to the DEM's hemisphere poleward of 40 degrees and
    densified before they are projected, so their edges stay true in polar
    stereographic."""
    from osgeo import osr
    gt = d.GetGeoTransform()
    w, n = gt[0], gt[3]
    e, s = w + gt[1] * d.RasterXSize, n + gt[5] * d.RasterYSize
    srs = osr.SpatialReference(wkt=d.GetProjection())
    wgs = osr.SpatialReference()
    wgs.ImportFromEPSG(4326)
    wgs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    # The hemisphere of the grid's centre (the pole, for these grids).
    lat = osr.CoordinateTransformation(srs, wgs).TransformPoint((w + e) / 2, (n + s) / 2)[1]
    south = lat < 0
    clip = ["-180", "-90", "180", "-40"] if south else ["-180", "40", "180", "90"]
    ll, proj, tif = t / "land-ll.gpkg", t / "land.gpkg", t / "land.tif"
    for f in (ll, proj, tif):
        f.unlink(missing_ok=True)
    for i, src in enumerate(sources):
        run("ogr2ogr", "-q", "-f", "GPKG", *(["-append"] if i else []), str(ll), src, "-nln", "land",
            "-clipsrc", *clip, "-makevalid", "-nlt", "MULTIPOLYGON")
    run("ogr2ogr", "-q", "-f", "GPKG", str(proj), str(ll), "-segmentize", "0.05",
        "-t_srs", d.GetProjection(), "-makevalid")
    run("gdal_rasterize", "-q", "-burn", "1", "-init", "0", "-ot", "Byte", "-te", str(w), str(s),
        str(e), str(n), "-ts", str(d.RasterXSize), str(d.RasterYSize), "-co", "COMPRESS=DEFLATE",
        str(proj), str(tif))
    md = gdal.Open(str(tif))
    m = md.GetRasterBand(1).ReadAsArray().astype(bool)
    md = None
    return m


def sea_level(d, z: np.ndarray, valid: np.ndarray, land: np.ndarray, geoid: str, t: Path,
              out: Path):
    """Write OUT, the DEM minus the geoid undulation on the DEM's grid, with
    every sea pixel (see SEA_TOP and OFFSHORE_TOP) set to -1 so the ramp
    colours it as sea."""
    src = "/vsicurl/" + geoid if geoid.startswith("http") else geoid
    n_tif = t / "geoid.tif"
    gt = d.GetGeoTransform()
    w, n = gt[0], gt[3]
    e, s = w + gt[1] * d.RasterXSize, n + gt[5] * d.RasterYSize
    run("gdalwarp", "-q", "-overwrite", "-t_srs", d.GetProjection(), "-te", str(w), str(s),
        str(e), str(n), "-ts", str(d.RasterXSize), str(d.RasterYSize), "-r", "bilinear",
        "-ot", "Float32", src, str(n_tif))
    nd = gdal.Open(str(n_tif))
    und = nd.GetRasterBand(1).ReadAsArray()
    nd = None
    h = np.where(valid, z - und, -9999).astype(np.float32)
    offshore = valid & ~land & (h > SEA_TOP) & (h < OFFSHORE_TOP)
    sea = (valid & (h <= SEA_TOP)) | offshore
    h[sea] = -1.0
    print(f"sea: {sea.sum() / max(valid.sum(), 1):.1%} of valid pixels, "
          f"{offshore.sum()} of them offshore above {SEA_TOP} m")
    drv = gdal.GetDriverByName("GTiff")
    o = drv.Create(str(out), d.RasterXSize, d.RasterYSize, 1, gdal.GDT_Float32,
                   ["COMPRESS=DEFLATE", "TILED=YES", "BIGTIFF=IF_SAFER"])
    o.SetGeoTransform(gt)
    o.SetProjection(d.GetProjection())
    o.GetRasterBand(1).SetNoDataValue(-9999)
    o.GetRasterBand(1).WriteArray(h)
    o = None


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
