"""Build every STAC document and README.md under catalog/ from the sources.

Inputs, all in the repository:

- tools/stores.yaml: what a person wrote about each store.
- tools/upstream.json and tools/upstream/<collection>.json: what the bucket
  said at the last sync (time attributes, variables, chunking, sampled chunk
  sizes). tools/sync.py writes them.
- tools/previews.json: what tools/render_previews.py drew, with the size and
  checksum of each thumbnail and overview COG.

Outputs: catalog/catalog.json, each subcatalog's catalog.json, each
collection.json, and every README.md. The AGENTS.md files are written by hand
and are never touched here.

The build is deterministic: running it twice changes nothing
(tests/test_build.py checks that the committed tree is what it produces).
"""
from __future__ import annotations

import datetime as dt
import json
import math
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
CATALOG = ROOT / "catalog"
STORES = ROOT / "tools" / "stores.yaml"
STATE = ROOT / "tools" / "upstream.json"
SUMMARIES = ROOT / "tools" / "upstream"
PREVIEWS = ROOT / "tools" / "previews.json"

PUBLIC_BASE = "https://data.source.coop/portolan-mirrors/era5"
HOSTING_PAGE = "https://source.coop/portolan-mirrors/era5"
REPO = "https://github.com/portolan-mirrors/era5"
BROWSER = "https://browser.portolan-sdi.org/#/external/"
CONTACT = "nissim@radiant.earth"
ARCO_REPO = "https://github.com/google-research/arco-era5"
CDS = "https://cds.climate.copernicus.eu/datasets/"
LICENCE_URL = "https://creativecommons.org/licenses/by/4.0/legalcode"
LICENCE_NOTICE = ("https://forum.ecmwf.int/t/cc-by-licence-to-replace-licence-to-use-"
                  "copernicus-products-on-02-july-2025/13464")
ZARR_V2 = "application/vnd.zarr; version=2"
COG = "image/tiff; application=geotiff; profile=cloud-optimized"
PORTOLAN = "https://schemas.portolan-sdi.org/portolan/v0.3.0/schema.json"
EXT = {
    "datacube": "https://stac-extensions.github.io/datacube/v2.3.0/schema.json",
    "file": "https://stac-extensions.github.io/file/v2.1.0/schema.json",
    "alternate": "https://stac-extensions.github.io/alternate-assets/v1.2.0/schema.json",
    "xarray": "https://stac-extensions.github.io/xarray-assets/v1.0.0/schema.json",
    "render": "https://stac-extensions.github.io/render/v2.0.0/schema.json",
    "contacts": "https://stac-extensions.github.io/contacts/v1.0.0/schema.json",
    "scientific": "https://stac-extensions.github.io/scientific/v1.0.0/schema.json",
}
DOIS = {
    "reanalysis-era5-single-levels": ("10.24381/cds.adbb2d47",
                                      "ERA5 hourly data on single levels from 1940 to present"),
    "reanalysis-era5-pressure-levels": ("10.24381/cds.bd0915c6",
                                        "ERA5 hourly data on pressure levels from 1940 to present"),
    "reanalysis-era5-complete": ("10.24381/cds.143582cf",
                                 "Complete ERA5 global atmospheric reanalysis"),
}
ATTRIBUTION = ("Contains modified Copernicus Climate Change Service (C3S) information. "
               "ERA5 is produced by ECMWF for C3S; the ARCO-ERA5 Zarr conversion is by "
               "Google Research. Neither the European Commission nor ECMWF is responsible "
               "for any use that may be made of the Copernicus information or data it contains.")
COORDS = {"time", "latitude", "longitude", "level", "hybrid", "values", "step",
          "valid_time", "number", "surface", "depthBelowLandLayer", "entireAtmosphere"}


def browser(url: str) -> str:
    return BROWSER + url.split("://", 1)[1]


def dump(path: Path, doc: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n")


def nav_links(published_json: str, title: str) -> list[dict]:
    return [
        {"rel": "alternate", "href": browser(published_json), "type": "text/html",
         "title": f"{title} in the Portolan data browser"},
        {"rel": "vcs", "href": REPO, "type": "text/html", "title": "Source repository"},
        {"rel": "issues", "href": f"{REPO}/issues", "type": "text/html", "title": "Issue tracker"},
        {"rel": "about", "href": HOSTING_PAGE, "type": "text/html",
         "title": "Hosting page on Source Cooperative"},
    ]


def nav_line(published_json: str) -> str:
    return (f"[Open in data browser]({browser(published_json)}) · "
            f"[Source repository]({REPO}) · [Report a problem]({REPO}/issues) · "
            f"[Hosting repository]({HOSTING_PAGE})")


def providers() -> list[dict]:
    return [
        {"name": "European Centre for Medium-Range Weather Forecasts (ECMWF), for the "
                 "Copernicus Climate Change Service (C3S)",
         "roles": ["producer", "licensor"],
         "url": "https://www.ecmwf.int/en/forecasts/dataset/ecmwf-reanalysis-v5",
         "description": "Produces ERA5 and publishes it in the Copernicus Climate Data Store "
                        "under CC BY 4.0."},
        {"name": "Google Research (ARCO-ERA5)",
         "roles": ["processor"],
         "url": ARCO_REPO,
         "description": "Converted ERA5 to the analysis-ready, cloud-optimized Zarr stores and "
                        "serves them from the public Google Cloud bucket "
                        "gcp-public-data-arco-era5. This catalog links those stores in place."},
        {"name": "Portolan Mirrors",
         "roles": ["host"],
         "url": HOSTING_PAGE,
         "email": CONTACT,
         "description": "Maintains this catalog: the STAC metadata, the previews and the "
                        "documentation. It hosts none of the ERA5 data."},
    ]


def contacts() -> list[dict]:
    return [{"name": "Portolan Mirrors", "organization": "Portolan Mirrors",
             "emails": [{"value": CONTACT}],
             "links": [{"rel": "about", "href": HOSTING_PAGE, "type": "text/html"}],
             "roles": ["host", "maintainer"]}]


def parse_date(s: str) -> dt.date:
    return dt.date.fromisoformat(s)


FORECAST = "single-level-forecast"


def time_extent(attrs: dict, cid: str = "") -> tuple[str, str, dt.date]:
    """First and last written time step, from the store's time attributes.

    Both ends are inclusive dates. The hourly stores run 00 to 23 UTC on each
    day. The forecast store's `time` is the initialisation, 06 and 18 UTC, so
    its steps run from 06 UTC on the first day to 18 UTC on the last (checked
    2026-12-24: 1939-12-31 18 UTC and 2026-12-01 06 UTC read as NaN).
    """
    start = parse_date(attrs["valid_time_start"])
    stop = max(parse_date(attrs["valid_time_stop"]), parse_date(attrs["valid_time_stop_era5t"]))
    first, last = ("06", "18") if cid == FORECAST else ("00", "23")
    return f"{start.isoformat()}T{first}:00:00Z", f"{stop.isoformat()}T{last}:00:00Z", stop


def written_times(cid: str, attrs: dict) -> int:
    """Time steps the store has written: one per hour, or two forecasts a day."""
    start = parse_date(attrs["valid_time_start"])
    _, _, stop = time_extent(attrs, cid)
    days = (stop - start).days + 1
    return days * (2 if cid == FORECAST else 24)


def chunks_per_step(arr: dict) -> int:
    n = 1
    for d, size, chunk in zip(arr["dims"], arr["shape"], arr["chunks"]):
        if d != "time":
            n *= math.ceil(size / chunk)
    return n


def estimated_bytes(cid: str, rec: dict, summary: dict) -> int:
    steps = written_times(cid, rec["attrs"])
    total = 0.0
    for v in summary["data_vars"]:
        total += rec["chunk_bytes"][v]["mean_bytes"] * chunks_per_step(summary["arrays"][v]) * steps
    return int(round(total, -9))  # to the nearest GB: it is an estimate


def human_bytes(n: float) -> str:
    for unit, f in (("PB", 1e15), ("TB", 1e12), ("GB", 1e9), ("MB", 1e6), ("kB", 1e3)):
        if n >= f:
            return f"{n / f:.1f} {unit}"
    return f"{n:.0f} bytes"


def var_entry(name: str, arr: dict) -> dict:
    a = arr["attrs"]
    entry = {"dimensions": arr["dims"], "type": "data",
             "description": a.get("long_name", name)}
    if a.get("units"):
        entry["unit"] = a["units"]
    for key, field in (("short_name", "era5:short_name"), ("GRIB_shortName", "era5:short_name"),
                       ("GRIB_paramId", "era5:param_id"), ("standard_name", "era5:standard_name"),
                       ("GRIB_stepType", "era5:step_type")):
        if a.get(key) and field not in entry and a[key] != "unknown":
            entry[field] = int(a[key]) if field == "era5:param_id" else a[key]
    entry["era5:chunks"] = arr["chunks"]
    return entry


def cube_dimensions(cid: str, coll: dict, summary: dict, start: str, end: str) -> dict:
    dims = summary["dims"]
    out: dict = {}
    out["time"] = {"type": "temporal", "extent": [start, end],
                   "step": "PT12H" if cid == FORECAST else "PT1H",
                   "description": "Written time steps. The store's time coordinate is allocated "
                                  f"further, to {dims['time']} entries; steps after the end of "
                                  "this extent read as NaN."}
    if cid == FORECAST:
        out["time"]["description"] = ("Forecast initialisation times, 06 and 18 UTC each day. " +
                                      out["time"]["description"])
    if "latitude" in dims and "values" not in dims:
        out["latitude"] = {"type": "spatial", "axis": "y", "extent": [-90.0, 90.0], "step": -0.25,
                           "reference_system": 4326, "unit": "degrees_north",
                           "description": f"{dims['latitude']} latitudes, stored from 90 N down to 90 S."}
        out["longitude"] = {"type": "spatial", "axis": "x", "extent": [0.0, 359.75], "step": 0.25,
                            "reference_system": 4326, "unit": "degrees_east",
                            "description": f"{dims['longitude']} longitudes from 0 to 359.75 E, "
                                           "not -180 to 180."}
    if "values" in dims:
        if coll["grid"] == "spectral":
            desc = (f"{dims['values']} real numbers: the {dims['values'] // 2} complex spherical "
                    "harmonic coefficients of a T639 triangular truncation, real and imaginary "
                    "parts interleaved, ordered by zonal wavenumber m then total wavenumber n. "
                    "Not a grid: transform before you map it.")
        else:
            desc = (f"{dims['values']} points of the N320 reduced Gaussian grid, row by row from "
                    "north to south, with latitude and longitude coordinate arrays on this "
                    "dimension.")
        out["values"] = {"type": "grid_point" if coll["grid"] != "spectral" else "spectral_coefficient",
                         "extent": [0, dims["values"] - 1], "description": desc}
    if "level" in dims:
        out["level"] = {"type": "pressure", "unit": "hPa", "values": coll["levels_hpa"],
                        "description": f"{dims['level']} pressure levels."}
    if "hybrid" in dims:
        out["hybrid"] = {"type": "model_level", "extent": [1, 137], "step": 1,
                         "description": "ERA5's 137 hybrid sigma-pressure model levels (L137), "
                                        "1 at the top of the atmosphere, 137 at the surface."}
    if "step" in dims:
        out["step"] = {"type": "forecast_step", "unit": "hours", "extent": [0, dims["step"] - 1],
                       "step": 1, "description": "Hours since the forecast initialisation time."}
    return out


GRID_TEXT = {
    "regular": ("Regular latitude-longitude, 0.25 degree: 721 latitudes from 90 N to 90 S "
                "(north first) and 1440 longitudes from 0 to 359.75 E"),
    "reduced_gaussian": ("ECMWF N320 reduced Gaussian grid, one `values` "
                         "dimension with `latitude` and `longitude` coordinate arrays"),
    "spectral": ("T639 spherical harmonic coefficients on one `values` dimension; "
                 "not a grid"),
}


def on_the_hour(value, start: str, end: str, cid: str) -> bool:
    """True when `value` is a written time step: a real timestamp, on the
    store's cadence (hourly; 06 and 18 UTC for the forecast store), inside the
    written extent. Only the exact form YYYY-MM-DDTHH:00:00 is accepted: no
    zone suffix, no date-only value (which xarray would read as a whole day)
    and no fractional seconds."""
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:00:00", value):
        return False
    try:
        t = dt.datetime.fromisoformat(value)
    except ValueError:
        return False
    first = dt.datetime.fromisoformat(start.rstrip("Z"))
    last = dt.datetime.fromisoformat(end.rstrip("Z"))
    hours = (6, 18) if cid == FORECAST else range(24)
    return (t.minute == t.second == t.microsecond == 0 and t.hour in hours
            and first <= t <= last)


def check_styles(cid: str, coll: dict, rec: dict, summary: dict) -> None:
    """Each style must select one written map of a variable the store has."""
    ids = [st["id"] for st in coll.get("styles", [])]
    if len(ids) != len(set(ids)) or "preview" in ids:
        raise SystemExit(f"{cid}: style ids must be unique and not 'preview': {ids}")
    start, end, _ = time_extent(rec["attrs"], cid)
    for st in coll.get("styles", []):
        bad = f"{cid}: style {st['id']!r}"
        arr = summary["arrays"].get(st["variable"])
        if (arr is None or st["variable"] not in summary["data_vars"] + summary["static_vars"]
                or not {"latitude", "longitude"} <= set(arr["dims"])):
            raise SystemExit(f"{bad} names {st['variable']!r}, which is not a mappable "
                             "variable of the store")
        need = set(arr["dims"]) - {"latitude", "longitude"}
        if set(st["sel"]) != need:
            raise SystemExit(f"{bad} must select exactly {sorted(need)}, not {sorted(st['sel'])}")
        size = dict(zip(arr["dims"], arr["shape"]))
        for dim, value in st["sel"].items():
            ok = {
                "time": lambda v: on_the_hour(v, start, end, cid),
                "level": lambda v: (not isinstance(v, bool)
                                    and v in coll.get("levels_hpa", [])),
                "hybrid": lambda v: (isinstance(v, int) and not isinstance(v, bool)
                                     and 1 <= v <= size["hybrid"]),
            }.get(dim, lambda v: False)(value)
            if not ok:
                raise SystemExit(f"{bad} selects {dim}={value!r}, which the store does not have")


def check_preview(cid: str, coll: dict, rec: dict, summary: dict) -> None:
    """Fail with a message a maintainer can act on, not a KeyError."""
    pv = coll["preview"]["variable"]
    if pv not in summary["arrays"] or pv not in rec.get("chunk_bytes", {}):
        raise SystemExit(
            f"{cid}: preview variable {pv!r} is no longer in the store. Choose another in "
            "tools/stores.yaml, run tools/render_previews.py, then rebuild.")
    check_styles(cid, coll, rec, summary)
    # The quickstart prints these, and its stated output must be what the code
    # prints, so they cannot be sanitised. Values that would need it stop the
    # build here, before any file is written.
    arr = summary["arrays"][pv]
    for value in (arr["attrs"].get("units", "unspecified"), *arr["dims"]):
        if md_cell(value) != value:
            raise SystemExit(f"{cid}: {pv} has units or a dimension name {value!r} that is not "
                             "safe to print in a README; choose another preview variable.")
    for v in summary["data_vars"]:
        arr = summary["arrays"][v]
        for d, size, chunk in zip(arr["dims"], arr["shape"], arr["chunks"]):
            if (d == "time" and chunk != 1) or (d in ("latitude", "longitude", "values")
                                                and chunk != size):
                raise SystemExit(
                    f"{cid}: {v} is chunked {arr['chunks']} on {arr['dims']}. The size "
                    "estimate and the access text assume one time step per chunk and whole-"
                    "globe chunks; update estimated_bytes and access_text before publishing.")
    full = chunks_per_step(summary["arrays"][pv])
    odd = sorted(v for v in summary["data_vars"]
                 if chunks_per_step(summary["arrays"][v]) != full)
    if odd:
        raise SystemExit(
            f"{cid}: {odd[:5]} need a different number of chunks per time step from {pv!r} "
            f"({full}). The access text gives one count for the whole store; update "
            "access_text before publishing.")
    missing = sorted(set(summary["data_vars"]) - set(rec.get("chunk_bytes", {})))
    if missing:
        raise SystemExit(f"{cid}: no sampled chunk size for {missing}; run tools/sync.py --resample")


def collection_doc(cid: str, coll: dict, cfg: dict, rec: dict, summary: dict,
                   preview: dict) -> dict:
    sub = coll["subcatalog"]
    rel = f"{sub}/{cid}"
    url = f"{PUBLIC_BASE}/{rel}/collection.json"
    store = coll["store"]
    https = f"{cfg['https_base']}/{store}"
    gs = f"{cfg['gs_base']}/{store}"
    start, end, _ = time_extent(rec["attrs"], cid)
    size = estimated_bytes(cid, rec, summary)
    datasets = [coll["cds_dataset"], *coll.get("cds_dataset_extra", [])]
    doi, doi_title = DOIS[datasets[0]]
    variables = {v: var_entry(v, summary["arrays"][v])
                 for v in summary["data_vars"] + summary["static_vars"] if v not in COORDS}
    p = coll["preview"]
    description = (
        f"{coll['summary'].strip()} The Zarr store is "
        f"[{store}]({coll['upstream_docs']}) in Google's public ARCO-ERA5 bucket, linked in "
        "place and read anonymously. The `zarr` asset opens it with xarray; "
        "[AGENTS.md](AGENTS.md) has the quirks and a worked query. "
        f"Every data chunk holds one time step of the whole globe, so the store suits reading "
        "maps, not long time series at one point."
    )
    doc = {
        "type": "Collection",
        "stac_version": "1.1.0",
        "stac_extensions": [PORTOLAN] + [EXT[k] for k in
                                         ("datacube", "file", "alternate", "xarray", "render",
                                          "contacts", "scientific")],
        "id": cid,
        "title": coll["title"],
        "description": description,
        "license": "CC-BY-4.0",
        "keywords": ["ERA5", "reanalysis", "climate", "weather", "ECMWF",
                     "Copernicus Climate Change Service", "ARCO-ERA5", "Zarr"],
        "providers": providers(),
        "contacts": contacts(),
        "attribution": ATTRIBUTION,
        "sci:doi": doi,
        "sci:citation": (f"Hersbach, H. et al. (2023): {doi_title}. Copernicus Climate Change "
                         f"Service (C3S) Climate Data Store (CDS), DOI: {doi}"),
        "extent": {"spatial": {"bbox": [[-180.0, -90.0, 180.0, 90.0]]},
                   "temporal": {"interval": [[start, end]]}},
        "updated": rec["synced"],
        "era5:valid_time_start": rec["attrs"]["valid_time_start"],
        "era5:valid_time_stop": rec["attrs"]["valid_time_stop"],
        "era5:valid_time_stop_era5t": rec["attrs"]["valid_time_stop_era5t"],
        "era5:grid": coll["grid"],
        "era5:access_pattern": ("map: each data-variable chunk is one time step of the whole globe; "
                                f"a full time step of one variable is "
                                f"{chunks_per_step(summary['arrays'][p['variable']])} chunk(s)"),
        "cube:dimensions": cube_dimensions(cid, coll, summary, start, end),
        "cube:variables": variables,
        # The render points at the 8-bit RGB overview, which is already colour
        # mapped. A render of the Zarr asset itself would need a variable, a time,
        # a level and, for the native stores, a regridding or a spectral
        # transform, none of which the render extension can express.
        "renders": {
            "preview": {
                "title": f"{preview['caption']} ({p['unit']}, colour range {p['vmin']} to "
                         f"{p['vmax']}, {p['cmap']})",
                "assets": ["overview"],
            },
            # Data styles: renders of the Zarr asset, with the variable and
            # the selection a TiTiler-xarray style tiler takes. Ranges are in
            # store units.
            **{st["id"]: {
                "title": st["title"],
                "assets": ["zarr"],
                "variable": st["variable"],
                "sel": [f"{k}={v}" for k, v in st["sel"].items()],
                "rescale": [st["rescale"]],
                "colormap_name": st["colormap"],
            } for st in coll.get("styles", [])},
        },
        "assets": {
            "zarr": {
                "href": https,
                "type": ZARR_V2,
                "roles": ["data"],
                "title": f"ARCO-ERA5 Zarr store {store} (Google Cloud, linked in place)",
                "description": (
                    f"Zarr v2 with consolidated metadata, read anonymously over HTTPS or as "
                    f"`{gs}`. {len(variables)} variables. file:size is an estimate, not a "
                    "measured total: the store holds too many objects to list. It is the mean "
                    "size of up to 1,000 listed chunk objects per variable, times the chunks "
                    "written so far. The publisher quotes "
                    f"{coll['publisher_size']} for the uncompressed data."),
                "file:size": size,
                "alternate": {"gs": {"href": gs, "title": "Google Cloud Storage URI (gcsfs, token='anon')"}},
                "xarray:open_kwargs": {"engine": "zarr", "consolidated": True, "chunks": None},
            },
            "thumbnail": {
                "href": "./thumbnail.png", "type": "image/png", "roles": ["thumbnail"],
                "title": preview["caption"],
                "description": (f"{preview['caption']}, read from one chunk of the linked "
                                f"store, in {p['unit']}, with coastlines from ERA5's land-sea "
                                "mask."),
                **preview["thumbnail"],
            },
            "overview": {
                "href": "./overview.tif", "type": COG, "roles": ["visual", "overview"],
                "title": f"Colour-mapped preview: {preview['caption']}",
                "description": (f"An 8-bit RGB picture of the thumbnail's field on the 0.25 "
                                f"degree grid, colour range {p['vmin']} to {p['vmax']} "
                                f"{p['unit']}. For display only: the data values are in the "
                                "Zarr store."),
                "datetime": preview["time"],
                **preview["overview"],
            },
        },
        "links": [
            {"rel": "root", "href": "../../catalog.json", "type": "application/json"},
            {"rel": "parent", "href": "../catalog.json", "type": "application/json"},
            {"rel": "self", "href": url, "type": "application/json"},
            {"rel": "describedby", "href": "./README.md", "type": "text/markdown",
             "title": "Collection README"},
            {"rel": "agents", "href": "./AGENTS.md", "type": "text/markdown",
             "title": "Collection agent guide"},
            {"rel": "via", "href": coll["upstream_docs"], "type": "text/html",
             "title": f"ARCO-ERA5 documentation for {store}"},
            {"rel": "store", "href": https, "type": ZARR_V2, "title": "Zarr store root"},
            # A store root is a prefix, and GET on it returns 404. The
            # consolidated metadata is a real object a client can fetch.
            {"rel": "describedby", "href": f"{https}/.zmetadata", "type": "application/json",
             "title": "Consolidated Zarr metadata of the store"},
            *[{"rel": "related", "href": f"{CDS}{d}", "type": "text/html",
               "title": f"{DOIS[d][1]} in the Copernicus Climate Data Store"} for d in datasets],
            {"rel": "cite-as", "href": f"https://doi.org/{doi}", "type": "text/html",
             "title": doi_title},
            {"rel": "license", "href": LICENCE_URL, "type": "text/html",
             "title": "Creative Commons Attribution 4.0 International"},
            *nav_links(url, coll["title"]),
        ],
    }
    return doc


def md_cell(text: str) -> str:
    """Upstream text, made safe for one Markdown table cell.

    Long names and units come from the store's metadata, which this repository
    does not control. Backticks, pipes and newlines are neutralised so no
    upstream value can open a code fence or break out of its cell.
    """
    return " ".join(str(text).split()).replace("`", "'").replace("|", "/")


def variable_table(summary: dict) -> str:
    rows = ["| Variable | Long name | Units | Dimensions |", "|---|---|---|---|"]
    for v in summary["data_vars"] + summary["static_vars"]:
        if v in COORDS:
            continue
        a = summary["arrays"][v]
        rows.append(f"| `{md_cell(v)}` | {md_cell(a['attrs'].get('long_name', ''))} | "
                    f"{md_cell(a['attrs'].get('units', ''))} | {md_cell(', '.join(a['dims']))} |")
    return "\n".join(rows)


def chunk_text(summary: dict) -> str:
    groups: dict[tuple, list[str]] = {}
    for v in summary["data_vars"]:
        a = summary["arrays"][v]
        groups.setdefault((tuple(a["dims"]), tuple(a["chunks"])), []).append(v)
    parts = []
    for (dims, chunks), vs in sorted(groups.items(), key=lambda kv: -len(kv[1])):
        shape = ", ".join(f"{d} {c}" for d, c in zip(dims, chunks))
        parts.append(f"{len(vs)} variable{'s' if len(vs) > 1 else ''}: {shape}")
    return md_cell("; ".join(parts))


def access_text(cid: str, coll: dict, pv: str, per_chunk: float, full: int,
                month_steps: int) -> str:
    """The read cost of a map and of a point series, from the sampled chunk sizes."""
    if full == 1:
        unit = "one time step"
        step_text = (f"Reading {unit} of `{pv}` is one chunk read, about "
                     f"{human_bytes(per_chunk)}.")
    else:
        what = "forecast step" if cid == FORECAST else "level chunk"
        step_text = (f"Reading one {what} of one time step of `{pv}` is one chunk read, about "
                     f"{human_bytes(per_chunk)}. A full time step of `{pv}`, every "
                     f"{'step' if cid == FORECAST else 'level'}, is {full} chunks, about "
                     f"{human_bytes(per_chunk * full)}.")
    month = ("a month of one forecast step at one point" if cid == FORECAST
             else ("a month of one level at one point" if full > 1
                   else "a month at one grid point"))
    return (f"{step_text} {month[0].upper()}{month[1:]} reads {month_steps} chunks, about "
            f"{human_bytes(per_chunk * month_steps)} for `{pv}`, to keep {month_steps} numbers.")


def styles_text(coll: dict) -> str:
    """A README section for the data styles in `renders`, when there are any."""
    styles = coll.get("styles", [])
    if not styles:
        return ""
    rows = "\n".join(
        f"| `{st['id']}` | `{st['variable']}` | "
        f"{', '.join(f'{k}={v}' for k, v in st['sel'].items())} | "
        f"{st['rescale'][0]} to {st['rescale'][1]} | `{st['colormap']}` |" for st in styles)
    return f"""## Styles

The `renders` of `collection.json` hold these styles of the Zarr asset, for a
TiTiler-xarray style tiler. Ranges are in the store's own units. Change `sel` to map
another time or level.

| Render | Variable | Selection | Range | Colormap |
|---|---|---|---|---|
{rows}

"""


def quickstart(cid: str, coll: dict, cfg: dict, summary: dict) -> str:
    """Open the store and print one variable's dimensions and units.

    The stated output comes from the same summary the sync writes, and
    tests/test_queries.py checks it against the live store.
    """
    pv = coll["preview"]["variable"]
    arr = summary["arrays"][pv]
    units = arr["attrs"].get("units", "unspecified")
    dims = tuple(arr["dims"])
    extra = ", decode_timedelta=False" if cid == FORECAST else ""
    fence = "`" * 3
    return f"""Needs `xarray`, `zarr` and `gcsfs`. Reads the metadata and coordinates, no data.

{fence}python
import gcsfs  # noqa: F401  (xarray reads gs:// through it)
import xarray as xr
import zarr  # noqa: F401

ds = xr.open_zarr("{cfg['gs_base']}/{coll['store']}", chunks=None,
                  storage_options={{"token": "anon"}}{extra})
print(ds["{pv}"].dims, ds["{pv}"].attrs.get("units", "unspecified"))
{fence}

{fence}text
{dims} {units}
{fence}"""


def collection_readme(cid: str, coll: dict, cfg: dict, rec: dict, summary: dict,
                      preview: dict, doc: dict) -> str:
    url = f"{PUBLIC_BASE}/{coll['subcatalog']}/{cid}/collection.json"
    store = coll["store"]
    start, end, _ = time_extent(rec["attrs"], cid)
    a = rec["attrs"]
    p = coll["preview"]
    pv = p["variable"]
    per_chunk = rec["chunk_bytes"][pv]["mean_bytes"]
    full = chunks_per_step(summary["arrays"][pv])
    month_steps = 62 if cid == FORECAST else 744
    cite_rows = "; ".join(f"[{DOIS[d][1]}]({CDS}{d}), DOI [{DOIS[d][0]}](https://doi.org/{DOIS[d][0]})"
                          for d in [coll["cds_dataset"], *coll.get("cds_dataset_extra", [])])
    return f"""# {coll['title']}

{nav_line(url)} · [AGENTS.md](AGENTS.md): quirks and a worked query

{coll['summary'].strip()}

![{preview['caption']}](thumbnail.png)

## The store

| | |
|---|---|
| Store | [`{store}`]({coll['upstream_docs']}), Zarr v2, consolidated metadata |
| HTTPS | `{cfg['https_base']}/{store}` (a prefix; GET on it returns 404) |
| Metadata | [`.zmetadata`]({cfg['https_base']}/{store}/.zmetadata), the consolidated Zarr metadata |
| Google Cloud | `{cfg['gs_base']}/{store}` (`storage_options={{"token": "anon"}}`) |
| Time range | {start} to {end}, {"forecasts from 06 and 18 UTC, steps 0 to 18 h" if cid == FORECAST else "hourly"} |
| Final ERA5 to | {a['valid_time_stop']} (later values are ERA5T and can still change) |
| Preliminary ERA5T to | {a['valid_time_stop_era5t']} |
| Grid | {GRID_TEXT[coll['grid']]} |
| Chunking | {chunk_text(summary)} |
| Variables | {len(doc['cube:variables'])} |
| Size | about {human_bytes(doc['assets']['zarr']['file:size'])} stored (estimated); {coll['publisher_size']} uncompressed, as the publisher states it |
| Licence | [CC BY 4.0]({LICENCE_URL}); [credit line](../../README.md#license-and-attribution) |
| Cite | {cite_rows} |

## Access pattern

{access_text(cid, coll, pv, per_chunk, full, month_steps)}

{styles_text(coll)}## Quickstart

{quickstart(cid, coll, cfg, summary)}

## Variables

{variable_table(summary)}

[The catalog README](../../README.md) covers what is shared by every store: the update lag,
the licence history, provenance and the daily sync. This catalog hosts only the metadata,
the thumbnail and a colour-mapped preview COG of {preview['caption']}.
"""


def subcatalog_docs(sid: str, sub: dict, colls: dict, updated: str) -> tuple[dict, str]:
    url = f"{PUBLIC_BASE}/{sid}/catalog.json"
    doc = {
        "type": "Catalog", "stac_version": "1.1.0", "stac_extensions": [PORTOLAN],
        "id": sid, "title": sub["title"],
        "description": sub["description"].strip() + " Read [AGENTS.md](AGENTS.md) to choose a store.",
        "updated": updated,
        "links": [
            {"rel": "root", "href": "../catalog.json", "type": "application/json"},
            {"rel": "parent", "href": "../catalog.json", "type": "application/json"},
            {"rel": "self", "href": url, "type": "application/json"},
            {"rel": "describedby", "href": "./README.md", "type": "text/markdown",
             "title": "Subcatalog README"},
            {"rel": "agents", "href": "./AGENTS.md", "type": "text/markdown",
             "title": "Subcatalog agent guide"},
            {"rel": "via", "href": f"{ARCO_REPO}#{'analysis-ready-data' if sid == 'analysis-ready' else 'raw-cloud-optimized-data'}",
             "type": "text/html", "title": "ARCO-ERA5 documentation"},
            {"rel": "license", "href": LICENCE_URL, "type": "text/html",
             "title": "Creative Commons Attribution 4.0 International"},
            *nav_links(url, sub["title"]),
            *[{"rel": "child", "href": f"./{cid}/collection.json", "type": "application/json",
               "title": c["title"]} for cid, c in colls.items()],
        ],
    }
    rows = "\n".join(
        f"| [{c['title']}]({browser(f'{PUBLIC_BASE}/{sid}/{cid}/collection.json')}) | "
        f"`{c['store']}` | {GRID_TEXT[c['grid']].split(':')[0].split(',')[0]} | "
        f"[README]({cid}/README.md) · [agent guide]({cid}/AGENTS.md) |"
        for cid, c in colls.items())
    readme = f"""# {sub['title']}

{nav_line(url)}

> Agents and scripts: read [AGENTS.md](AGENTS.md) first.

{sub['description'].strip()}

| Collection | Store | Grid | Docs |
|---|---|---|---|
{rows}

All of them are licensed CC BY 4.0. See the [catalog README](../README.md) for attribution.
"""
    return doc, readme


def root_docs(cfg: dict, state: dict, updated: str) -> tuple[dict, str]:
    url = f"{PUBLIC_BASE}/catalog.json"
    title = "ERA5 reanalysis: ARCO-ERA5 Zarr stores"
    description = (
        "A catalog of [ERA5](https://www.ecmwf.int/en/forecasts/dataset/ecmwf-reanalysis-v5), "
        "ECMWF's hourly global reanalysis of the atmosphere, land surface and ocean waves from "
        "1940 to a few days ago, produced for the Copernicus Climate Change Service. It "
        "describes the Zarr stores of Google's [ARCO-ERA5](" + ARCO_REPO + "), linked in place "
        "in a public Google Cloud bucket and read with xarray without an account. The "
        "analysis-ready stores are on a regular 0.25 degree grid; the cloud-optimized stores "
        "keep ECMWF's native grids. Licensed CC BY 4.0. Read [AGENTS.md](AGENTS.md) first.")
    doc = {
        "type": "Catalog", "stac_version": "1.1.0", "stac_extensions": [PORTOLAN],
        "id": "era5", "title": title, "description": description, "updated": updated,
        "links": [
            {"rel": "root", "href": "./catalog.json", "type": "application/json", "title": title},
            {"rel": "self", "href": url, "type": "application/json", "title": title},
            {"rel": "describedby", "href": "./README.md", "type": "text/markdown",
             "title": "Catalog README"},
            {"rel": "agents", "href": "./AGENTS.md", "type": "text/markdown",
             "title": "Catalog agent guide"},
            {"rel": "icon", "href": "./_assets/icon.png", "type": "image/png",
             "title": "ERA5 catalog icon, cut from the 2 m temperature preview"},
            {"rel": "via", "href": ARCO_REPO, "type": "text/html",
             "title": "ARCO-ERA5 on GitHub (Google Research)"},
            {"rel": "related", "href": f"{CDS}reanalysis-era5-single-levels", "type": "text/html",
             "title": "ERA5 in the Copernicus Climate Data Store"},
            {"rel": "license", "href": LICENCE_URL, "type": "text/html",
             "title": "Creative Commons Attribution 4.0 International"},
            *nav_links(url, title),
            *[{"rel": "child", "href": f"./{sid}/catalog.json", "type": "application/json",
               "title": s["title"]} for sid, s in cfg["subcatalogs"].items()],
        ],
    }
    rows = []
    for cid, c in cfg["collections"].items():
        a = state["collections"][cid]["attrs"]
        start, end, _ = time_extent(a, cid)
        rows.append(
            f"| [{c['title']}]({browser(f'{PUBLIC_BASE}/{c['subcatalog']}/{cid}/collection.json')}) | "
            f"{cfg['subcatalogs'][c['subcatalog']]['title'].split(',')[0].replace('ERA5 ', '')} | "
            f"{start[:10]} to {end[:10]} | [README]({c['subcatalog']}/{cid}/README.md) · "
            f"[agent guide]({c['subcatalog']}/{cid}/AGENTS.md) |")
    readme = f"""# {title}

{nav_line(url)}

> Agents and scripts: read [AGENTS.md](AGENTS.md) first.

{description}

A reanalysis runs a fixed version of a weather forecast model and assimilates past
observations into it, so every hour since 1940 has a complete, physically consistent global
picture. ECMWF describes ERA5 in [Hersbach et al. (2020)](https://doi.org/10.1002/qj.3803)
and on its [ERA5 page](https://www.ecmwf.int/en/forecasts/dataset/ecmwf-reanalysis-v5).

## Collections

| Collection | Group | Time range | Docs |
|---|---|---|---|
{chr(10).join(rows)}

The groups follow the bucket's own layout: [analysis-ready](analysis-ready/README.md)
(`ar/`) and [cloud-optimized](cloud-optimized/README.md) (`co/`). Time ranges are read from
each store's metadata at the last sync.

## Reading the stores

Every data variable in every store has a chunk length of 1 on `time`, and each chunk spans
the whole globe. The stores suit maps, one time step at a time, and are poor for long
series at one point: each collection README gives the read cost for its store. For long
point series, fetch the time-chunked ERA5 from the
[Copernicus Climate Data Store](https://cds.climate.copernicus.eu/), which needs an
account, or read a short window here. Units are written the way GRIB writes them:
`m s**-1` is metres per second. In the collection READMEs, the time range, ERA5 and ERA5T
dates, chunking and variables come from each store's metadata at the last sync. The stored
size is an estimate: mean sampled chunk size times the chunks written, with chunk sizes
re-sampled only when a variable is new, rechunked or had no chunks at the last sample. The
rest is kept by hand: the grid description and the publisher's uncompressed size in
`tools/stores.yaml` and `tools/build_catalog.py`, the choice of Climate Data Store dataset
in `tools/stores.yaml`, and the dataset titles and DOIs in `tools/build_catalog.py`.

## What is not here

- **ERA5-Land.** The ARCO-ERA5 bucket has no ERA5-Land store. ECMWF's own
  [ERA5-Land ARCO Zarr](https://confluence.ecmwf.int/spaces/CKB/pages/536218894/ERA5-Land+hourly+Analysis+Ready+Cloud+Optimised+ARCO+data+on+single+levels+from+1950+to+present+Product+User+Guide+PUG)
  is read through the Climate Data Store with an account and API key, so this catalog does
  not link it.
- **Older and regridded ARCO stores.** The bucket also holds frozen 1959 to 2022 or 2023
  copies and coarser regriddings (64 by 32 up to 1440 by 721 points) under `ar/1959-*`. The stores here supersede
  them. `ar/model-level-1h-0p25deg.zarr-v2` holds only a `.zgroup` and is left out.
- **The raw GRIB and NetCDF files** under `raw/`.

## Update lag

ARCO's documentation says the final ERA5 is "updated on a monthly cadence (on roughly the 9th
of each month) with a 3 month delay", and the preliminary ERA5T arrives "with approximately 1
week delay". Each store's `.zattrs` records both ends: `valid_time_stop` for ERA5 and
`valid_time_stop_era5t` for ERA5T, and each collection README shows them. ECMWF replaces
ERA5T with final ERA5 once it is ready, so values in the last three months can change.
Source: [ARCO-ERA5 overview]({ARCO_REPO}#overview).

## License and attribution

ERA5 is released under [CC BY 4.0]({LICENCE_URL}). The Climate Data Store's catalogue API
gives `CC-BY-4.0` for each ERA5 dataset. Credit it as:

> {ATTRIBUTION}

Before 2 July 2025, ERA5 was under the Licence to use Copernicus Products. ECMWF
[replaced that licence with CC BY 4.0]({LICENCE_NOTICE}) for the Climate Data Store, the
Atmosphere Data Store and the CEMS Early Warning Data Store on that date. The ARCO-ERA5
README still cites the old licence, at a URL that now returns 404. Each collection lists its
Climate Data Store DOI.

## How this catalog stays current

`.github/workflows/sync.yml` runs daily, because ERA5T arrives daily. It checks that the
bucket is not requester-pays, then reads the bucket listing of `ar/` and `co/` (two
requests), each store's `.zattrs`, and the md5 of each `.zmetadata`. It downloads a
`.zmetadata` only when that md5 moved, and lists one page of chunk objects only for a
variable that is new, rechunked, or had no chunks at the last sample, for the size estimate. It never reads a data chunk. When
a store's time range or metadata change, the job rewrites that collection's extent,
`cube:dimensions`, variables, size estimate and README, publishes the metadata to Source
Cooperative, and commits it. When nothing changed, it commits nothing and uploads nothing. A store that appears in the bucket is reported in an issue, not added: a person
reads it first. The thumbnails and preview COGs show a fixed date and are not rebuilt.

## Where the data comes from

- Producer and licensor: ECMWF, for the Copernicus Climate Change Service.
- Zarr conversion and hosting: [Google Research, ARCO-ERA5]({ARCO_REPO}), cited as Carver,
  R. W. and Merose, A. (2023), "ARCO-ERA5: An Analysis-Ready Cloud-Optimized Reanalysis
  Dataset", 22nd Conference on AI for Environmental Science, AMS.
- This catalog: [Portolan Mirrors]({HOSTING_PAGE}), {CONTACT}. Built by the scripts in the
  [source repository]({REPO}).
"""
    return doc, readme


def build(cfg: dict, state: dict, summaries: dict, previews: dict) -> None:
    """Write every generated file under catalog/ from in-memory inputs.

    tools/sync.py calls this before it saves its new state, so a failed build
    leaves the old state in place and the next run retries.
    """
    for cid, coll in cfg["collections"].items():
        check_preview(cid, coll, state["collections"][cid], summaries[cid])
    by_sub: dict[str, dict] = {s: {} for s in cfg["subcatalogs"]}
    updates = []
    for cid, coll in cfg["collections"].items():
        rec = state["collections"][cid]
        summary = summaries[cid]
        doc = collection_doc(cid, coll, cfg, rec, summary, previews[cid])
        base = CATALOG / coll["subcatalog"] / cid
        dump(base / "collection.json", doc)
        (base / "README.md").write_text(collection_readme(cid, coll, cfg, rec, summary,
                                                          previews[cid], doc))
        by_sub[coll["subcatalog"]][cid] = coll
        updates.append((coll["subcatalog"], rec["synced"]))
    for sid, sub in cfg["subcatalogs"].items():
        upd = max(u for s, u in updates if s == sid)
        doc, readme = subcatalog_docs(sid, sub, by_sub[sid], upd)
        dump(CATALOG / sid / "catalog.json", doc)
        (CATALOG / sid / "README.md").write_text(readme)
    doc, readme = root_docs(cfg, state, max(u for _, u in updates))
    dump(CATALOG / "catalog.json", doc)
    (CATALOG / "README.md").write_text(readme)


def load_inputs() -> tuple[dict, dict, dict, dict]:
    cfg = yaml.safe_load(STORES.read_text())
    state = json.loads(STATE.read_text())
    summaries = {cid: json.loads((SUMMARIES / f"{cid}.json").read_text())
                 for cid in cfg["collections"]}
    previews = json.loads(PREVIEWS.read_text())
    return cfg, state, summaries, previews


def main() -> int:
    build(*load_inputs())
    return 0


if __name__ == "__main__":
    sys.exit(main())
