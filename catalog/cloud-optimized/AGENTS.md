# AGENTS.md: ERA5 cloud-optimized stores, native grids

These stores hold ERA5 as ECMWF produced it, converted from GRIB to Zarr "with no other
modifications", in the words of the
[ARCO README](https://github.com/google-research/arco-era5#introduction). Use the
[analysis-ready stores](../analysis-ready/AGENTS.md) unless you need the native grid.

| You need | Open | Grid |
|---|---|---|
| Hourly surface analysis fields (2 m temperature, pressure, cloud, soil) | [single-level-reanalysis](single-level-reanalysis/AGENTS.md) | N320 reduced Gaussian |
| Precipitation, snowfall, radiation from the short forecasts | [single-level-forecast](single-level-forecast/AGENTS.md) | N320 reduced Gaussian |
| Log surface pressure and surface geopotential, spectral | [single-level-surface](single-level-surface/AGENTS.md) | T639 spectral |
| Model-level temperature, vorticity, divergence, vertical velocity | [model-level-wind](model-level-wind/AGENTS.md) | T639 spectral |
| Model-level humidity, cloud and ozone | [model-level-moisture](model-level-moisture/AGENTS.md) | N320 reduced Gaussian |

## The two native grids

- **N320 reduced Gaussian.** All points sit on one `values` dimension, row by row from north
  to south, with `latitude` and `longitude` arrays on the same dimension. Rows have fewer
  points towards the poles. The variable attribute `GRIB_pl` lists the points in each row.
  Find the point nearest a location with an argmin over the coordinate arrays; the collection
  guides show it.
- **T639 spectral.** `values` holds spherical harmonic coefficients, not grid values. A
  coefficient is not a place. Transform the field to a grid before you look at any value
  other than the first, which is the global mean. `tools/render_previews.py` in the
  [source repository](https://github.com/portolan-mirrors/era5) does the transform with
  pyshtools and states the convention it uses.

`time` is the analysis time everywhere except in `single-level-forecast`, where it is the
forecast start; align a forecast with the others on its `valid_time`. The N320 stores and
the T639 stores share nothing else: their `values` indexes mean different things.
