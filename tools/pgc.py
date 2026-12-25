"""What this catalog mirrors: the publisher's product collections, and shared constants.

One entry per collection in the publisher's static STAC
(https://pgc-opendata-dems.s3.us-west-2.amazonaws.com/pgc-data-stac.json), at the
level where items hang: <project>/<strips|mosaics>/<version>/<res>. The ids are the
publisher's own collection ids, as its STAC API names them
(https://stac.pgc.umn.edu/api/v1/collections).
"""
from __future__ import annotations

BUCKET = "pgc-opendata-dems"
BUCKET_URL = f"https://{BUCKET}.s3.us-west-2.amazonaws.com"
STAC_ROOT = f"{BUCKET_URL}/pgc-data-stac.json"
STAC_API = "https://stac.pgc.umn.edu/api/v1"

SLUG = "pgc-dems"
PUBLIC = f"https://data.source.coop/portolan-mirrors/{SLUG}"
S3_BASE = f"s3://us-west-2.opendata.source.coop/portolan-mirrors/{SLUG}"
ABOUT = f"https://source.coop/portolan-mirrors/{SLUG}"
REPO = f"https://github.com/portolan-mirrors/{SLUG}"
CONTACT = "nissim@radiant.earth"

PROJECTS = {
    "arcticdem": {
        "title": "ArcticDEM",
        "page": "https://www.pgc.umn.edu/data/arcticdem/",
        "crs": "EPSG:3413",
        "crs_name": "NSIDC Sea Ice Polar Stereographic North (EPSG:3413)",
        "acknowledgement": ("DEMs provided by the Polar Geospatial Center under NSF-OPP awards "
                            "1043681, 1559691, 1542736, 1810976, and 2129685."),
        "aws": "https://registry.opendata.aws/pgc-arcticdem/",
    },
    "rema": {
        "title": "REMA",
        "page": "https://www.pgc.umn.edu/data/rema/",
        "crs": "EPSG:3031",
        "crs_name": "Antarctic Polar Stereographic (EPSG:3031)",
        "acknowledgement": ("DEMs provided by the Byrd Polar and Climate Research Center and the "
                            "Polar Geospatial Center under NSF-OPP awards 1043681, 1542736, "
                            "1543501, 1559691, 1810976, and 2129685."),
        "aws": "https://registry.opendata.aws/pgc-rema/",
    },
    "earthdem": {
        "title": "EarthDEM",
        "page": "https://www.pgc.umn.edu/data/earthdem/",
        "crs": "UTM",
        "crs_name": "the UTM zone of each strip (WGS84)",
        # The acknowledgement policy names no EarthDEM statement; PGC's services
        # statement applies to all data access.
        "acknowledgement": None,
        "aws": None,
    },
}

# PGC's acknowledgement for any use of its services, including data access.
ACK_SERVICES = ("Geospatial support for this work provided by the Polar Geospatial Center under "
                "NSF-OPP awards 1043681, 1559691, 2129685, and 2434541.")
ACK_POLICY = "https://www.pgc.umn.edu/guides/user-services/acknowledgement-policy/"
PRODUCTS_GUIDE = ("https://www.pgc.umn.edu/guides/stereo-derived-elevation-models/"
                  "pgc-dem-products-arcticdem-rema-and-earthdem/")
LICENSE_URL = "https://creativecommons.org/licenses/by/4.0/legalcode"

ARCTIC_AUTHORS = ("Porter, C., Howat, I., Noh, M.J., Husby, E., Khuvis, S., Danish, E., Tomko, K., "
                  "Gardiner, J., Negrete, A., Yadav, B., Klassen, J., Kelleher, C., Cloutier, M., "
                  "Bakker, J., Enos, J., Arnold, G., Bauer, G., and Morin, P.")
EARTH_AUTHORS = ("Porter, Claire; Howat, Ian; Husby, Erik; Noh, Myoung-Jon; Khuvis, Samuel; "
                 "Danish, Evan; Tomko, Karen; Gardiner, Judith; Negrete, Adelaide; Yadav, "
                 "Bidhyananda; Klassen, James; Kelleher, Cole; Cloutier, Michael; Bakker, Jesse; "
                 "Power, Devin; Enos, Jeremy; Arnold, Galen; Bauer, Greg; Morin, Paul")

# Citations quoted from the acknowledgement policy (last updated 2026-02-17).
CITATIONS = {
    ("arcticdem", "strips"): (f"{ARCTIC_AUTHORS}, 2023, \u201cArcticDEM \u2013 Strips, Version 4.1\u201d, "
                              "https://doi.org/10.7910/DVN/3VDC4W, Harvard Dataverse, V1, [Date Accessed].",
                              "https://doi.org/10.7910/DVN/3VDC4W"),
    ("arcticdem", "mosaics"): (f"{ARCTIC_AUTHORS}, 2023, \u201cArcticDEM \u2013 Mosaics, Version 4.1\u201d, "
                               "https://doi.org/10.7910/DVN/3VDC4W, Harvard Dataverse, V1, [Date Accessed].",
                               "https://doi.org/10.7910/DVN/3VDC4W"),
    ("rema", "strips"): ("Howat, Ian, et al., 2022, \u201cThe Reference Elevation Model of Antarctica \u2013 "
                         "Strips, Version 4.1\u201d, https://doi.org/10.7910/DVN/X7NDNY, Harvard Dataverse, "
                         "V1, [Date Accessed].", "https://doi.org/10.7910/DVN/X7NDNY"),
    ("rema", "mosaics"): ("Howat, Ian, et al., 2022, \u201cThe Reference Elevation Model of Antarctica \u2013 "
                          "Mosaics, Version 2\u201d, https://doi.org/10.7910/DVN/EBW8UC, Harvard Dataverse, "
                          "V1, [Date Accessed].", "https://doi.org/10.7910/DVN/EBW8UC"),
    ("earthdem", "strips"): (f"{EARTH_AUTHORS}, 2024, \u201cEarthDEM \u2013 Strips, Version 4.1\u201d, "
                             "https://doi.org/10.7910/DVN/YJAH5X, Harvard Dataverse, V1, [Date Accessed].",
                             "https://doi.org/10.7910/DVN/YJAH5X"),
}
# The release each citation in PGC's guide names: "Strips, Version 4.1" is
# s2s041. The guide gives no citation for s2s042 or ArcticDEM mosaic v3.0.
CITED_VERSION = {("arcticdem", "strips"): "s2s041", ("arcticdem", "mosaics"): "v4.1",
                 ("rema", "strips"): "s2s041", ("rema", "mosaics"): "v2.0",
                 ("earthdem", "strips"): "s2s041"}


def citation(c: dict) -> tuple[str | None, str | None, bool]:
    """(text, DOI, whether it names this collection's own release)."""
    text, doi = CITATIONS.get((c["project"], c["kind"]), (None, None))
    return text, doi, CITED_VERSION.get((c["project"], c["kind"])) == c["version"]


REMA_PAPER = ("Howat, I. M., Porter, C., Smith, B. E., Noh, M.-J., and Morin, P., The Reference "
              "Elevation Model of Antarctica, The Cryosphere, 13, 665-674, "
              "https://doi.org/10.5194/tc-13-665-2019, 2019.")


def _c(project, kind, version, res):
    # PGC's API ids keep the dot (arcticdem-mosaics-v4.1-2m); a Portolan
    # collection id may not hold one, so it becomes a hyphen here.
    cid = f"{project}-{kind}-{version.replace('.', '-')}-{res}"
    prefix = f"{project}/{kind}/{version}/{res}/"
    return {"id": cid, "project": project, "kind": kind, "version": version, "res": res,
            "prefix": prefix, "api_id": f"{project}-{kind}-{version}-{res}", "listing": prefix.strip("/").replace("/", "_"),
            "upstream_json": f"{BUCKET_URL}/{project}/{kind}/{version}/{res}.json",
            "vrt": (f"{BUCKET_URL}/{project}/{kind}/{version}/{res}_dem_tiles.vrt"
                    if kind == "mosaics" else None)}


COLLECTIONS = [
    _c("arcticdem", "strips", "s2s042", "2m"),
    _c("arcticdem", "strips", "s2s041", "2m"),
    _c("arcticdem", "mosaics", "v4.1", "2m"),
    _c("arcticdem", "mosaics", "v4.1", "10m"),
    _c("arcticdem", "mosaics", "v4.1", "32m"),
    _c("arcticdem", "mosaics", "v3.0", "2m"),
    _c("arcticdem", "mosaics", "v3.0", "10m"),
    _c("arcticdem", "mosaics", "v3.0", "32m"),
    _c("rema", "strips", "s2s042", "2m"),
    _c("rema", "strips", "s2s041", "2m"),
    _c("rema", "mosaics", "v2.0", "2m"),
    _c("rema", "mosaics", "v2.0", "10m"),
    _c("rema", "mosaics", "v2.0", "32m"),
    _c("earthdem", "strips", "s2s041", "2m"),
]
BY_ID = {c["id"]: c for c in COLLECTIONS}


def index_file(part: str) -> str:
    """Path of one index file under <collection>/index/.

    A strip collection has one file per year partition, each the data asset
    of a year item, so each is an items.parquet: a mirror of the rows that
    item stands for. A mosaic collection has one file, a collection-level
    data asset with no items over it, so it gets a name that says what its
    rows are.
    """
    return "tiles.parquet" if part == "all" else f"{part}/items.parquet"


def overview_source(c: dict) -> str:
    """The collection whose 32 m VRT the mosaic overview is built from (same version)."""
    return BY_ID[f"{c['project']}-mosaics-{c['version'].replace('.', '-')}-32m"]["id"]


# Thumbnail frames. Mosaic collections of one version share one overview, so
# each resolution's thumbnail frames a different part of it: a detail for 2 m,
# a region for 10 m, most of the domain for 32 m. The whole domain spans every
# longitude, and a 3:2 Web Mercator frame of the full width is mostly empty
# mid-latitudes with the data in a strip along one edge, so 32 m frames the
# largest sector that fills a 3:2 card. (name, west, south, east, north)
THUMB_FOCUS = {
    "arcticdem-mosaics-v4-1-32m": ("the Arctic from Alaska to Scandinavia", -170.0, 52.0, 40.0, 84.0),
    "arcticdem-mosaics-v3-0-32m": ("the Arctic from Alaska to Scandinavia", -170.0, 52.0, 40.0, 84.0),
    "rema-mosaics-v2-0-32m": ("West Antarctica and the Antarctic Peninsula", -150.0, -85.0, -30.0, -62.0),
    "arcticdem-mosaics-v4-1-2m": ("Svalbard", 9.0, 76.3, 34.0, 80.9),
    "arcticdem-mosaics-v4-1-10m": ("Greenland", -75.0, 59.0, -10.0, 84.0),
    "arcticdem-mosaics-v3-0-2m": ("Iceland", -25.0, 63.0, -13.0, 67.0),
    "arcticdem-mosaics-v3-0-10m": ("Alaska", -170.0, 54.0, -130.0, 72.0),
    "rema-mosaics-v2-0-2m": ("the Antarctic Peninsula", -75.0, -75.0, -55.0, -63.0),
    "rema-mosaics-v2-0-10m": ("the coast of East Antarctica", 60.0, -72.0, 120.0, -64.0),
}
