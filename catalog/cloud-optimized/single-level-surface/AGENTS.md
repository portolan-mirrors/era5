# AGENTS.md: ERA5 hourly surface pressure and orography, spherical harmonics

Store: `gs://gcp-public-data-arco-era5/co/single-level-surface.zarr-v2`. Two variables:
`lnsp`, the natural logarithm of surface pressure in Pa, and `z`, the surface geopotential.
Both are T639 spherical harmonic coefficients, not grid values.

## Read the coefficients of one hour

```python
import numpy as np
import gcsfs  # noqa: F401  (xarray reads gs:// through it)
import xarray as xr
import zarr  # noqa: F401

ds = xr.open_zarr("gs://gcp-public-data-arco-era5/co/single-level-surface.zarr-v2",
                  chunks=None, storage_options={"token": "anon"})
c = ds["lnsp"].sel(time="2025-07-15T12:00").values
print(c.size, c[:4])
print(f"global mean of ln(sp): {c[0]:.4f}, exp of it: {np.exp(c[0]) / 100:.1f} hPa")
```

Output on 2026-12-24:

```text
410240 [1.1495870e+01 0.0000000e+00 7.4900314e-04 0.0000000e+00]
global mean of ln(sp): 11.4959, exp of it: 983.1 hPa
```

## Quirks

- **The layout.** The 410,240 numbers are 205,120 complex coefficients, real then imaginary
  part, ordered by zonal wavenumber m (0 to 639), and within each m by total wavenumber n
  (m to 639). The imaginary part of every m = 0 coefficient is 0, as the output shows.
- **Transforming to a grid.** With pyshtools, scale each m > 0 coefficient by the square
  root of 2, negate the imaginary part to get the sine coefficient, and synthesise with
  4-pi normalisation and no Condon-Shortley phase. Synthesised this way, `lnsp` for
  2025-07-15 12 UTC correlated with the log of the analysis-ready `surface_pressure` at
  r = 0.9998. `spectral_to_grid` in `tools/render_previews.py` in the
  [source repository](https://github.com/portolan-mirrors/era5) is the code.
- **The first coefficient is the area-weighted global mean** of the field under that
  convention. The mean of `lnsp` is not the log of the mean pressure.
- **Surface pressure for model levels.** `exp(lnsp)` is the surface pressure that sets the
  pressure of each level in [model-level-wind](../model-level-wind/AGENTS.md) and
  [model-level-moisture](../model-level-moisture/AGENTS.md).
