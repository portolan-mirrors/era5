"""Read what the ARCO-ERA5 bucket says about itself, cheaply and anonymously.

Every request here is a small metadata read against the public bucket:

- the bucket listing of ar/ and co/ with a delimiter (new stores appear here),
- each store's .zattrs (about 200 bytes; it carries valid_time_start,
  valid_time_stop, valid_time_stop_era5t and last_updated),
- each store's .zmetadata (consolidated metadata, 10 to 600 kB),
- one listing page of up to 1000 chunk objects per data variable, for the
  size estimate.

No chunk of data is read. The bucket is not requester-pays: the bucket
resource carries no billing.requesterPays, and anonymous reads succeed.
"""
from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

BUCKET = "gcp-public-data-arco-era5"
API = f"https://storage.googleapis.com/storage/v1/b/{BUCKET}"
OBJ = f"https://storage.googleapis.com/{BUCKET}"
UA = {"User-Agent": "portolan-mirrors-era5-sync"}


def _get(url: str, tries: int = 5) -> bytes:
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(2 ** i)
    raise AssertionError("unreachable")


def get_json(url: str):
    return json.loads(_get(url))


def requester_pays() -> bool:
    """True if the bucket bills the reader. Checked before any volume read."""
    meta = get_json(f"{API}?fields=billing")
    return bool(meta.get("billing", {}).get("requesterPays", False))


def list_stores(prefix: str) -> list[str]:
    """Store paths (without trailing slash) directly under prefix."""
    out, token = [], None
    while True:
        q = {"delimiter": "/", "prefix": prefix, "fields": "prefixes,nextPageToken"}
        if token:
            q["pageToken"] = token
        page = get_json(f"{API}/o?{urllib.parse.urlencode(q)}")
        out += [p.rstrip("/") for p in page.get("prefixes", [])]
        token = page.get("nextPageToken")
        if not token:
            return sorted(out)


def object_meta(key: str) -> dict:
    q = urllib.parse.urlencode({"fields": "name,size,md5Hash,etag,updated,generation"})
    return get_json(f"{API}/o/{urllib.parse.quote(key, safe='')}?{q}")


def store_attrs(store: str) -> dict:
    return get_json(f"{OBJ}/{store}/.zattrs")


def store_zmetadata(store: str) -> dict:
    return get_json(f"{OBJ}/{store}/.zmetadata")["metadata"]


def _dims(attrs: dict) -> list[str]:
    d = attrs.get("_ARRAY_DIMENSIONS", [])
    return json.loads(d) if isinstance(d, str) else list(d)


def summarize(zmeta: dict) -> dict:
    """The parts of consolidated metadata the catalog describes."""
    arrays = {}
    for key, zarray in zmeta.items():
        if not key.endswith("/.zarray"):
            continue
        name = key[: -len("/.zarray")]
        attrs = zmeta.get(f"{name}/.zattrs", {})
        arrays[name] = {
            "dims": _dims(attrs),
            "shape": zarray["shape"],
            "chunks": zarray["chunks"],
            "dtype": zarray["dtype"],
            "compressor": (zarray.get("compressor") or {}).get("cname")
            or (zarray.get("compressor") or {}).get("id"),
            "fill_value": zarray.get("fill_value"),
            "order": zarray.get("order"),
            "attrs": {k: attrs[k] for k in (
                "long_name", "short_name", "units", "standard_name", "GRIB_paramId",
                "GRIB_shortName", "GRIB_stepType", "GRIB_gridType", "calendar",
            ) if k in attrs},
        }
    dims: dict[str, int] = {}
    for a in arrays.values():
        for d, n in zip(a["dims"], a["shape"]):
            dims[d] = n
    coord_names = set(dims) | {"latitude", "longitude", "valid_time", "number",
                               "surface", "depthBelowLandLayer", "entireAtmosphere"}
    data_vars = sorted(n for n, a in arrays.items()
                       if n not in coord_names and "time" in a["dims"]
                       and len(a["dims"]) > 1)
    static_vars = sorted(n for n, a in arrays.items()
                         if n not in coord_names and "time" not in a["dims"]
                         and len(a["dims"]) >= 1)
    return {
        "zarr_format": next(iter(zmeta.get(".zgroup", {}).values()), None)
        if isinstance(zmeta.get(".zgroup"), dict) else None,
        "dims": dims,
        "arrays": arrays,
        "data_vars": data_vars,
        "static_vars": static_vars,
    }


def mean_chunk_bytes(store: str, var: str, max_pages: int = 1) -> tuple[float, int]:
    """Mean size of up to 1000 chunk objects of one variable, and the sample size."""
    sizes, token = [], None
    for _ in range(max_pages):
        q = {"prefix": f"{store}/{var}/", "fields": "items(name,size),nextPageToken",
             "maxResults": "1000"}
        if token:
            q["pageToken"] = token
        page = get_json(f"{API}/o?{urllib.parse.urlencode(q)}")
        sizes += [int(i["size"]) for i in page.get("items", [])
                  if not i["name"].rsplit("/", 1)[-1].startswith(".")]
        token = page.get("nextPageToken")
        if not token:
            break
    return (sum(sizes) / len(sizes) if sizes else 0.0), len(sizes)


def sample_chunk_sizes(store: str, variables: list[str], workers: int = 16) -> dict:
    with ThreadPoolExecutor(workers) as ex:
        res = list(ex.map(lambda v: mean_chunk_bytes(store, v), variables))
    return {v: {"mean_bytes": round(m, 1), "sampled": n} for v, (m, n) in zip(variables, res)}
