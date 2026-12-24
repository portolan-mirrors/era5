"""Render the thumbnail and the overview COG of each collection.

Each preview is one field at one time, read from the linked ARCO store with a
handful of chunk reads: one chunk for a regular or reduced Gaussian field, one
chunk per level group for a model-level field. Nothing is bulk-downloaded.

Outputs, per collection in tools/stores.yaml:

- catalog/<subcatalog>/<collection>/thumbnail.png, 900 x 600 (3:2), the field
  over coastlines drawn from ERA5's own land-sea mask, with a colour bar.
- catalog/<subcatalog>/<collection>/overview.tif, an 8-bit RGB cloud-optimized
  GeoTIFF of the same colour-mapped field on the 0.25 degree grid, EPSG:4326,
  longitudes -180 to 180. Git ignores it; tools/publish.py uploads it.
- catalog/_assets/icon.png, the catalog logo, cut from the 2 m temperature field.
- tools/previews.json, what was drawn: the time, the level and its pressure,
  the colour range, the field's own minimum and maximum, and the size and
  sha256 multihash of the thumbnail and the COG. tools/build_catalog.py reads
  them from here, so a CI checkout without the COGs still builds the STAC.

Native grids are put on the 0.25 degree grid for display only:

- N320 reduced Gaussian fields by nearest neighbour along each Gaussian row.
- T639 spherical harmonic fields by synthesis with pyshtools, using the 4-pi
  normalisation without the Condon-Shortley phase. This matches ECMWF's
  convention: the synthesised log surface pressure correlates with the
  analysis-ready store's surface_pressure at r = 0.9998 (checked 2026-12-24).

Run: python tools/render_previews.py [collection ...]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parent.parent
STORES = ROOT / "tools" / "stores.yaml"
PREVIEWS = ROOT / "tools" / "previews.json"
ANON = {"token": "anon"}
NLAT, NLON = 721, 1440
LATS = np.linspace(90, -90, NLAT)
LONS = np.arange(NLON) * 0.25  # 0 .. 359.75 east, as in the ARCO grid


def open_store(cfg: dict, path: str):
    import xarray as xr
    return xr.open_zarr(f"{cfg['gs_base']}/{path}", chunks=None,
                        storage_options=ANON, decode_timedelta=False)


def model_level_pressures(attrs: dict) -> np.ndarray:
    """Full-level pressures in hPa for a 1013.25 hPa surface, from GRIB_pv.

    GRIB_pv holds the 138 half-level a coefficients (Pa) then the 138 b
    coefficients. A full level's pressure is the mean of its two half levels.
    """
    pv = attrs["GRIB_pv"]
    pv = np.array(json.loads(pv) if isinstance(pv, str) else pv, dtype="f8")
    a, b = pv[:138], pv[138:]
    half = a + b * 101325.0
    return (half[:-1] + half[1:]) / 2 / 100.0


def spectral_to_grid(coeffs: np.ndarray) -> np.ndarray:
    """T639 ECMWF spectral coefficients to the 721 x 1440 0.25 degree grid."""
    import pyshtools as sh
    T = 639
    cz = coeffs[0::2].astype("f8") + 1j * coeffs[1::2].astype("f8")
    cilm = np.zeros((2, T + 1, T + 1))
    k = 0
    for m in range(T + 1):
        n = np.arange(m, T + 1)
        seg = cz[k:k + len(n)]
        k += len(n)
        f = 1.0 if m == 0 else np.sqrt(2.0)
        cilm[0, n, m] = f * seg.real
        cilm[1, n, m] = -f * seg.imag
    if k != len(cz):
        raise ValueError(f"expected {k} complex coefficients, got {len(cz)}")
    x = sh.SHCoeffs.from_array(cilm, normalization="4pi", csphase=1, lmax=T)
    g = x.expand(grid="DH2", lmax=719, extend=True).data  # 1441 x 2881
    return g[::2, ::2][:NLAT, :NLON]


def gaussian_to_grid(values: np.ndarray, lat: np.ndarray, pl: list[int]) -> np.ndarray:
    """N320 reduced Gaussian values to the 0.25 degree grid, nearest neighbour."""
    starts = np.concatenate([[0], np.cumsum(pl)[:-1]])
    row_lats = lat[starts]
    out = np.empty((NLAT, NLON), dtype="f4")
    # Nearest Gaussian row for each output latitude.
    rows = np.abs(row_lats[None, :] - LATS[:, None]).argmin(axis=1)
    for i, r in enumerate(rows):
        n = pl[r]
        j = np.rint(LONS / 360.0 * n).astype(int) % n
        out[i] = values[starts[r] + j]
    return out


TRANSFORMS = {
    None: lambda a: a,
    "kelvin_to_celsius": lambda a: a - 273.15,
    "metres_to_mm": lambda a: a * 1000.0,
    "lnsp_to_hpa": lambda a: np.exp(a) / 100.0,
    "per_second_to_1e5": lambda a: a * 1e5,
    "kgkg_to_gkg": lambda a: a * 1000.0,
}


def read_field(cfg: dict, coll: dict) -> tuple[np.ndarray, dict]:
    p = coll["preview"]
    ds = open_store(cfg, coll["store"])
    var = ds[p["variable"]]
    t = np.datetime64(p["time"])
    info: dict = {"variable": p["variable"], "time": p["time"] + ":00Z"}
    sel = {"time": t}
    if "step_hours" in p:
        steps = ds["step"].values
        idx = int(np.argmin(np.abs(steps - p["step_hours"])))
        sel["step"] = steps[idx]
        info["step_hours"] = float(steps[idx])
    if "target_pressure_hpa" in p:
        # Not every variable carries GRIB_pv; any one in the store that does
        # gives the same L137 coefficients.
        src = next(v.attrs for v in [var, *ds.data_vars.values()] if "GRIB_pv" in v.attrs)
        pres = model_level_pressures(src)
        level = int(np.argmin(np.abs(pres - p["target_pressure_hpa"]))) + 1
        info["model_level"] = level
        info["model_level_pressure_hpa"] = round(float(pres[level - 1]), 1)
        sel["hybrid"] = level
    arr = var.sel(**sel).values.astype("f8")
    grid = coll["grid"]
    if grid == "regular":
        field = arr
    elif grid == "spectral":
        field = spectral_to_grid(arr)
    else:
        pl = var.attrs["GRIB_pl"]
        pl = json.loads(pl) if isinstance(pl, str) else list(pl)
        lat = ds["latitude"].values
        field = gaussian_to_grid(arr, lat, pl)
    field = TRANSFORMS[p.get("transform")](field)
    info["field_min"] = round(float(np.nanmin(field)), 3)
    info["field_max"] = round(float(np.nanmax(field)), 3)
    info["vmin"], info["vmax"], info["unit"] = p["vmin"], p["vmax"], p["unit"]
    info["long_name"] = var.attrs.get("long_name", p["variable"])
    return field, info


def land_sea_mask(cfg: dict) -> np.ndarray:
    ds = open_store(cfg, "ar/full_37-1h-0p25deg-chunk-1.zarr-v3")
    lsm = ds["land_sea_mask"]
    if "time" in lsm.dims:
        # The time axis is allocated from 1900, but data start in 1940: an
        # unwritten chunk reads as NaN. Any written hour gives the same mask.
        lsm = lsm.sel(time=np.datetime64(ds.attrs["valid_time_start"]))
    values = lsm.values
    if not np.isfinite(values).any():
        raise ValueError("land_sea_mask read as all NaN")
    return values


def to_west_east(a: np.ndarray) -> np.ndarray:
    """Roll 0..359.75 E columns to -180..179.75."""
    return np.roll(a, NLON // 2, axis=1)


def norm_for(p: dict):
    from matplotlib import colors
    if "gamma" in p:
        return colors.PowerNorm(p["gamma"], vmin=p["vmin"], vmax=p["vmax"])
    return colors.Normalize(vmin=p["vmin"], vmax=p["vmax"])


def caption(coll: dict, info: dict) -> str:
    when = info["time"].replace("T", " ").replace(":00Z", " UTC")
    bits = [coll["preview"].get("label", info["long_name"])]
    if "model_level" in info:
        bits.append(f"model level {info['model_level']} (about {info['model_level_pressure_hpa']:.0f} hPa)")
    if "step_hours" in info:
        bits.append(f"{info['step_hours']:.0f} h forecast from {when}")
    else:
        bits.append(when)
    return ", ".join(bits)


def render_thumbnail(coll: dict, field: np.ndarray, lsm: np.ndarray, info: dict, out: Path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    p = coll["preview"]
    fig = plt.figure(figsize=(9, 6), dpi=100)
    ax = fig.add_axes([0.0, 0.2, 1.0, 0.75])
    im = ax.imshow(to_west_east(field), extent=[-180, 180, -90, 90], cmap=p["cmap"],
                   norm=norm_for(p), interpolation="nearest", aspect="auto")
    ax.contour(np.linspace(-180, 180, NLON, endpoint=False), LATS, to_west_east(lsm),
               levels=[0.5], colors="#222222", linewidths=0.5)
    ax.set_xlim(-180, 180)
    ax.set_ylim(-90, 90)
    ax.set_axis_off()
    cax = fig.add_axes([0.1, 0.13, 0.8, 0.03])
    cb = fig.colorbar(im, cax=cax, orientation="horizontal", extend="both")
    cb.set_label(info["unit"], fontsize=10, labelpad=2)
    fig.text(0.5, 0.02, caption(coll, info), ha="center", fontsize=10.5)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=100)
    plt.close(fig)
    # A 256-colour palette PNG is a third of the size and looks the same.
    from PIL import Image
    Image.open(out).convert("RGB").quantize(256, dither=Image.Dither.NONE).save(out, optimize=True)


def write_cog(coll: dict, field: np.ndarray, out: Path):
    import matplotlib
    import rasterio
    from rasterio.transform import from_origin
    p = coll["preview"]
    cmap = matplotlib.colormaps[p["cmap"]]
    rgba = cmap(norm_for(p)(to_west_east(field)))
    rgb = (np.clip(rgba[..., :3], 0, 1) * 255).round().astype("uint8").transpose(2, 0, 1)
    # Pixel centres sit on the 0.25 degree grid points, so the 721 rows span
    # 90.125 N to 90.125 S and the 1440 columns -180.125 to 179.875.
    transform = from_origin(-180.125, 90.125, 0.25, 0.25)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".tmp.tif")
    with rasterio.open(tmp, "w", driver="GTiff", width=NLON, height=NLAT, count=3,
                       dtype="uint8", crs="EPSG:4326", transform=transform,
                       photometric="RGB") as dst:
        dst.write(rgb)
    from rasterio.shutil import copy as rio_copy
    rio_copy(tmp, out, driver="COG", compress="DEFLATE", overview_resampling="average",
             blocksize=256)
    tmp.unlink()


def file_facts(path: Path) -> dict:
    import hashlib
    data = path.read_bytes()
    return {"file:size": len(data), "file:checksum": "1220" + hashlib.sha256(data).hexdigest()}


def render_icon(field: np.ndarray, out: Path):
    """A 256 px square of 2 m temperature over Africa and Europe, with the name."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import colors
    w = to_west_east(field)
    # Rows 90 N .. 90 S, columns -180 .. 180: take 60 N to 30 S, 30 W to 60 E.
    crop = w[120:481, 600:961]
    fig = plt.figure(figsize=(2.56, 2.56), dpi=100)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.imshow(crop, cmap="RdYlBu_r", norm=colors.Normalize(-40, 45), interpolation="nearest")
    ax.set_axis_off()
    ax.text(0.5, 0.5, "ERA5", transform=ax.transAxes, ha="center", va="center",
            fontsize=46, fontweight="bold", color="white",
            path_effects=[__import__("matplotlib.patheffects", fromlist=["x"]).withStroke(
                linewidth=4, foreground="#222222")])
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=100)
    plt.close(fig)


def main(argv: list[str]) -> int:
    cfg = yaml.safe_load(STORES.read_text())
    wanted = argv or list(cfg["collections"])
    previews = json.loads(PREVIEWS.read_text()) if PREVIEWS.exists() else {}
    lsm = land_sea_mask(cfg)
    for cid in wanted:
        coll = cfg["collections"][cid]
        field, info = read_field(cfg, coll)
        rel = Path(coll["subcatalog"]) / cid
        thumb = ROOT / "catalog" / rel / "thumbnail.png"
        cog = ROOT / "catalog" / rel / "overview.tif"
        render_thumbnail(coll, field, lsm, info, thumb)
        write_cog(coll, field, cog)
        if cid == "single-and-pressure-levels":
            render_icon(field, ROOT / "catalog" / "_assets" / "icon.png")
        info["caption"] = caption(coll, info)
        info["thumbnail"] = file_facts(thumb)
        info["overview"] = file_facts(cog)
        previews[cid] = info
        print(cid, json.dumps(info))
    PREVIEWS.write_text(json.dumps(previews, indent=2, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
