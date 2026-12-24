# ERA5 hourly, surface and 37 pressure levels, 0.25 degree

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/era5/analysis-ready/single-and-pressure-levels/collection.json) · [Source repository](https://github.com/portolan-mirrors/era5) · [Report a problem](https://github.com/portolan-mirrors/era5/issues) · [Hosting repository](https://source.coop/portolan-mirrors/era5)

> Agents and scripts: read [AGENTS.md](AGENTS.md) first. It has the quirks of this store
> and a query that was run against it.

Hourly ERA5 reanalysis from 1940 on a regular 0.25 degree grid: every surface (single-level) variable that ARCO ingested, and the main upper-air variables on the 37 ERA5 pressure levels from 1000 to 1 hPa, in one Zarr store. The Zarr store is [ar/full_37-1h-0p25deg-chunk-1.zarr-v3](https://github.com/google-research/arco-era5#025-pressure-and-surface-level-data) in Google's public ARCO-ERA5 bucket, linked in place and read anonymously. The `zarr` asset opens it with xarray; [AGENTS.md](AGENTS.md) has the quirks and a worked query. Every chunk holds one time step, so the store suits reading maps of the globe, not long time series at one point.

![2 metre temperature, 2025-07-15 12:00 UTC](thumbnail.png)

## The store

| | |
|---|---|
| Store | [`ar/full_37-1h-0p25deg-chunk-1.zarr-v3`](https://github.com/google-research/arco-era5#025-pressure-and-surface-level-data), Zarr v2, consolidated metadata |
| HTTPS | `https://storage.googleapis.com/gcp-public-data-arco-era5/ar/full_37-1h-0p25deg-chunk-1.zarr-v3` |
| Google Cloud | `gs://gcp-public-data-arco-era5/ar/full_37-1h-0p25deg-chunk-1.zarr-v3` (`storage_options={"token": "anon"}`) |
| Time range | 1940-01-01T00:00:00Z to 2026-12-18T23:00:00Z, hourly |
| Final ERA5 to | 2026-09-30 |
| Preliminary ERA5T to | 2026-12-18 |
| Grid | Regular latitude-longitude, 0.25 degree: 721 latitudes from 90 N to 90 S (north first) and 1440 longitudes from 0 to 359.75 E |
| Chunking | 262 variables: time 1, latitude 721, longitude 1440; 11 variables: time 1, level 37, latitude 721, longitude 1440 |
| Variables | 273 |
| Size | about 1.1 PB stored (estimated); 2.05 PB uncompressed, as the publisher states it |

These values come from the store's own metadata at the last sync and change with it.

## Which access pattern this store suits

Every array has a chunk length of 1 on `time`, and each chunk spans the whole globe.
Reading one time step of one variable is one chunk read of about 2.4 MB for
the `2m_temperature` preview field. That makes the store good for maps: one hour of the globe, or a
region at a time. It is poor for long time series at one point: a month at one grid point
reads 744 whole chunks, about 1.7 GB for `2m_temperature`, to
keep 744 numbers. For long point series, fetch the time-chunked ERA5 time series
from the [Copernicus Climate Data Store](https://cds.climate.copernicus.eu/), which needs an
account, or read a short window here.

## Update lag

ARCO's documentation says the final ERA5 is "updated on a monthly cadence (on roughly the 9th
of each month) with a 3 month delay", and the preliminary ERA5T arrives "with approximately 1
week delay". The store's `.zattrs` records both ends: `valid_time_stop` for ERA5 and
`valid_time_stop_era5t` for ERA5T. ECMWF replaces ERA5T with final ERA5 once it is ready, so
values in the last three months can change. Source: [ARCO-ERA5 overview](https://github.com/google-research/arco-era5#overview).

## Variables

| Variable | Long name | Units | Dimensions |
|---|---|---|---|
| `100m_u_component_of_wind` | 100 metre U wind component | m s**-1 | time, latitude, longitude |
| `100m_v_component_of_wind` | 100 metre V wind component | m s**-1 | time, latitude, longitude |
| `10m_u_component_of_neutral_wind` | Neutral wind at 10 m u-component | m s**-1 | time, latitude, longitude |
| `10m_u_component_of_wind` | 10 metre U wind component | m s**-1 | time, latitude, longitude |
| `10m_v_component_of_neutral_wind` | Neutral wind at 10 m v-component | m s**-1 | time, latitude, longitude |
| `10m_v_component_of_wind` | 10 metre V wind component | m s**-1 | time, latitude, longitude |
| `10m_wind_gust_since_previous_post_processing` | 10 metre wind gust since previous post-processing | m s**-1 | time, latitude, longitude |
| `2m_dewpoint_temperature` | 2 metre dewpoint temperature | K | time, latitude, longitude |
| `2m_temperature` | 2 metre temperature | K | time, latitude, longitude |
| `air_density_over_the_oceans` | Air density over the oceans | kg m**-3 | time, latitude, longitude |
| `angle_of_sub_gridscale_orography` | Angle of sub-gridscale orography | radians | time, latitude, longitude |
| `anisotropy_of_sub_gridscale_orography` | Anisotropy of sub-gridscale orography | ~ | time, latitude, longitude |
| `benjamin_feir_index` | Benjamin-Feir index | dimensionless | time, latitude, longitude |
| `boundary_layer_dissipation` | Boundary layer dissipation | J m**-2 | time, latitude, longitude |
| `boundary_layer_height` | Boundary layer height | m | time, latitude, longitude |
| `charnock` | Charnock | ~ | time, latitude, longitude |
| `clear_sky_direct_solar_radiation_at_surface` | Clear-sky direct solar radiation at surface | J m**-2 | time, latitude, longitude |
| `cloud_base_height` | Cloud base height | m | time, latitude, longitude |
| `coefficient_of_drag_with_waves` | Coefficient of drag with waves | dimensionless | time, latitude, longitude |
| `convective_available_potential_energy` | Convective available potential energy | J kg**-1 | time, latitude, longitude |
| `convective_inhibition` | Convective inhibition | J kg**-1 | time, latitude, longitude |
| `convective_precipitation` | Convective precipitation | m | time, latitude, longitude |
| `convective_rain_rate` | Convective rain rate | kg m**-2 s**-1 | time, latitude, longitude |
| `convective_snowfall` | Convective snowfall | m of water equivalent | time, latitude, longitude |
| `convective_snowfall_rate_water_equivalent` | Convective snowfall rate water equivalent | kg m**-2 s**-1 | time, latitude, longitude |
| `downward_uv_radiation_at_the_surface` | Downward UV radiation at the surface | J m**-2 | time, latitude, longitude |
| `duct_base_height` | Duct base height | m | time, latitude, longitude |
| `eastward_gravity_wave_surface_stress` | Eastward gravity wave surface stress | N m**-2 s | time, latitude, longitude |
| `eastward_turbulent_surface_stress` | Eastward turbulent surface stress | N m**-2 s | time, latitude, longitude |
| `evaporation` | Evaporation | m of water equivalent | time, latitude, longitude |
| `forecast_albedo` | Forecast albedo | (0 - 1) | time, latitude, longitude |
| `forecast_logarithm_of_surface_roughness_for_heat` | Forecast logarithm of surface roughness for heat | ~ | time, latitude, longitude |
| `forecast_surface_roughness` | Forecast surface roughness | m | time, latitude, longitude |
| `fraction_of_cloud_cover` | Fraction of cloud cover | (0 - 1) | time, level, latitude, longitude |
| `free_convective_velocity_over_the_oceans` | Free convective velocity over the oceans | m s**-1 | time, latitude, longitude |
| `friction_velocity` | Friction velocity | m s**-1 | time, latitude, longitude |
| `geopotential` | Geopotential | m**2 s**-2 | time, level, latitude, longitude |
| `geopotential_at_surface` | Geopotential | m**2 s**-2 | time, latitude, longitude |
| `gravity_wave_dissipation` | Gravity wave dissipation | J m**-2 | time, latitude, longitude |
| `high_cloud_cover` | High cloud cover | (0 - 1) | time, latitude, longitude |
| `high_vegetation_cover` | High vegetation cover | (0 - 1) | time, latitude, longitude |
| `ice_temperature_layer_1` | Ice temperature layer 1 | K | time, latitude, longitude |
| `ice_temperature_layer_2` | Ice temperature layer 2 | K | time, latitude, longitude |
| `ice_temperature_layer_3` | Ice temperature layer 3 | K | time, latitude, longitude |
| `ice_temperature_layer_4` | Ice temperature layer 4 | K | time, latitude, longitude |
| `instantaneous_10m_wind_gust` | Instantaneous 10 metre wind gust | m s**-1 | time, latitude, longitude |
| `instantaneous_eastward_turbulent_surface_stress` | Instantaneous eastward turbulent surface stress | N m**-2 | time, latitude, longitude |
| `instantaneous_large_scale_surface_precipitation_fraction` | Instantaneous large-scale surface precipitation fraction | (0 - 1) | time, latitude, longitude |
| `instantaneous_moisture_flux` | Instantaneous moisture flux | kg m**-2 s**-1 | time, latitude, longitude |
| `instantaneous_northward_turbulent_surface_stress` | Instantaneous northward turbulent surface stress | N m**-2 | time, latitude, longitude |
| `instantaneous_surface_sensible_heat_flux` | Instantaneous surface sensible heat flux | W m**-2 | time, latitude, longitude |
| `k_index` | K index | K | time, latitude, longitude |
| `lake_bottom_temperature` | Lake bottom temperature | K | time, latitude, longitude |
| `lake_cover` | Lake cover | (0 - 1) | time, latitude, longitude |
| `lake_depth` | Lake total depth | m | time, latitude, longitude |
| `lake_ice_depth` | Lake ice total depth | m | time, latitude, longitude |
| `lake_ice_temperature` | Lake ice surface temperature | K | time, latitude, longitude |
| `lake_mix_layer_depth` | Lake mix-layer depth | m | time, latitude, longitude |
| `lake_mix_layer_temperature` | Lake mix-layer temperature | K | time, latitude, longitude |
| `lake_shape_factor` | Lake shape factor | dimensionless | time, latitude, longitude |
| `lake_total_layer_temperature` | Lake total layer temperature | K | time, latitude, longitude |
| `land_sea_mask` | Land-sea mask | (0 - 1) | time, latitude, longitude |
| `large_scale_precipitation` | Large-scale precipitation | m | time, latitude, longitude |
| `large_scale_precipitation_fraction` | Large-scale precipitation fraction | s | time, latitude, longitude |
| `large_scale_rain_rate` | Large scale rain rate | kg m**-2 s**-1 | time, latitude, longitude |
| `large_scale_snowfall` | Large-scale snowfall | m of water equivalent | time, latitude, longitude |
| `large_scale_snowfall_rate_water_equivalent` | Large scale snowfall rate water equivalent | kg m**-2 s**-1 | time, latitude, longitude |
| `leaf_area_index_high_vegetation` | Leaf area index, high vegetation | m**2 m**-2 | time, latitude, longitude |
| `leaf_area_index_low_vegetation` | Leaf area index, low vegetation | m**2 m**-2 | time, latitude, longitude |
| `low_cloud_cover` | Low cloud cover | (0 - 1) | time, latitude, longitude |
| `low_vegetation_cover` | Low vegetation cover | (0 - 1) | time, latitude, longitude |
| `maximum_2m_temperature_since_previous_post_processing` | Maximum temperature at 2 metres since previous post-processing | K | time, latitude, longitude |
| `maximum_individual_wave_height` | Maximum individual wave height | m | time, latitude, longitude |
| `maximum_total_precipitation_rate_since_previous_post_processing` | Maximum total precipitation rate since previous post-processing | kg m**-2 s**-1 | time, latitude, longitude |
| `mean_boundary_layer_dissipation` | Mean boundary layer dissipation | W m**-2 | time, latitude, longitude |
| `mean_convective_precipitation_rate` | Mean convective precipitation rate | kg m**-2 s**-1 | time, latitude, longitude |
| `mean_convective_snowfall_rate` | Mean convective snowfall rate | kg m**-2 s**-1 | time, latitude, longitude |
| `mean_direction_of_total_swell` | Mean direction of total swell | degrees | time, latitude, longitude |
| `mean_direction_of_wind_waves` | Mean direction of wind waves | degrees | time, latitude, longitude |
| `mean_eastward_gravity_wave_surface_stress` | Mean eastward gravity wave surface stress | N m**-2 | time, latitude, longitude |
| `mean_eastward_turbulent_surface_stress` | Mean eastward turbulent surface stress | N m**-2 | time, latitude, longitude |
| `mean_evaporation_rate` | Mean evaporation rate | kg m**-2 s**-1 | time, latitude, longitude |
| `mean_gravity_wave_dissipation` | Mean gravity wave dissipation | W m**-2 | time, latitude, longitude |
| `mean_large_scale_precipitation_fraction` | Mean large-scale precipitation fraction | Proportion | time, latitude, longitude |
| `mean_large_scale_precipitation_rate` | Mean large-scale precipitation rate | kg m**-2 s**-1 | time, latitude, longitude |
| `mean_large_scale_snowfall_rate` | Mean large-scale snowfall rate | kg m**-2 s**-1 | time, latitude, longitude |
| `mean_northward_gravity_wave_surface_stress` | Mean northward gravity wave surface stress | N m**-2 | time, latitude, longitude |
| `mean_northward_turbulent_surface_stress` | Mean northward turbulent surface stress | N m**-2 | time, latitude, longitude |
| `mean_period_of_total_swell` | Mean period of total swell | s | time, latitude, longitude |
| `mean_period_of_wind_waves` | Mean period of wind waves | s | time, latitude, longitude |
| `mean_potential_evaporation_rate` | Mean potential evaporation rate | kg m**-2 s**-1 | time, latitude, longitude |
| `mean_runoff_rate` | Mean runoff rate | kg m**-2 s**-1 | time, latitude, longitude |
| `mean_sea_level_pressure` | Mean sea level pressure | Pa | time, latitude, longitude |
| `mean_snow_evaporation_rate` | Mean snow evaporation rate | kg m**-2 s**-1 | time, latitude, longitude |
| `mean_snowfall_rate` | Mean snowfall rate | kg m**-2 s**-1 | time, latitude, longitude |
| `mean_snowmelt_rate` | Mean snowmelt rate | kg m**-2 s**-1 | time, latitude, longitude |
| `mean_square_slope_of_waves` | Mean square slope of waves | dimensionless | time, latitude, longitude |
| `mean_sub_surface_runoff_rate` | Mean sub-surface runoff rate | kg m**-2 s**-1 | time, latitude, longitude |
| `mean_surface_direct_short_wave_radiation_flux` | Mean surface direct short-wave radiation flux | W m**-2 | time, latitude, longitude |
| `mean_surface_direct_short_wave_radiation_flux_clear_sky` | Mean surface direct short-wave radiation flux, clear sky | W m**-2 | time, latitude, longitude |
| `mean_surface_downward_long_wave_radiation_flux` | Mean surface downward long-wave radiation flux | W m**-2 | time, latitude, longitude |
| `mean_surface_downward_long_wave_radiation_flux_clear_sky` | Mean surface downward long-wave radiation flux, clear sky | W m**-2 | time, latitude, longitude |
| `mean_surface_downward_short_wave_radiation_flux` | Mean surface downward short-wave radiation flux | W m**-2 | time, latitude, longitude |
| `mean_surface_downward_short_wave_radiation_flux_clear_sky` | Mean surface downward short-wave radiation flux, clear sky | W m**-2 | time, latitude, longitude |
| `mean_surface_downward_uv_radiation_flux` | Mean surface downward UV radiation flux | W m**-2 | time, latitude, longitude |
| `mean_surface_latent_heat_flux` | Mean surface latent heat flux | W m**-2 | time, latitude, longitude |
| `mean_surface_net_long_wave_radiation_flux` | Mean surface net long-wave radiation flux | W m**-2 | time, latitude, longitude |
| `mean_surface_net_long_wave_radiation_flux_clear_sky` | Mean surface net long-wave radiation flux, clear sky | W m**-2 | time, latitude, longitude |
| `mean_surface_net_short_wave_radiation_flux` | Mean surface net short-wave radiation flux | W m**-2 | time, latitude, longitude |
| `mean_surface_net_short_wave_radiation_flux_clear_sky` | Mean surface net short-wave radiation flux, clear sky | W m**-2 | time, latitude, longitude |
| `mean_surface_runoff_rate` | Mean surface runoff rate | kg m**-2 s**-1 | time, latitude, longitude |
| `mean_surface_sensible_heat_flux` | Mean surface sensible heat flux | W m**-2 | time, latitude, longitude |
| `mean_top_downward_short_wave_radiation_flux` | Mean top downward short-wave radiation flux | W m**-2 | time, latitude, longitude |
| `mean_top_net_long_wave_radiation_flux` | Mean top net long-wave radiation flux | W m**-2 | time, latitude, longitude |
| `mean_top_net_long_wave_radiation_flux_clear_sky` | Mean top net long-wave radiation flux, clear sky | W m**-2 | time, latitude, longitude |
| `mean_top_net_short_wave_radiation_flux` | Mean top net short-wave radiation flux | W m**-2 | time, latitude, longitude |
| `mean_top_net_short_wave_radiation_flux_clear_sky` | Mean top net short-wave radiation flux, clear sky | W m**-2 | time, latitude, longitude |
| `mean_total_precipitation_rate` | Mean total precipitation rate | kg m**-2 s**-1 | time, latitude, longitude |
| `mean_vertical_gradient_of_refractivity_inside_trapping_layer` | Mean vertical gradient of refractivity inside trapping layer | m**-1 | time, latitude, longitude |
| `mean_vertically_integrated_moisture_divergence` | Mean vertically integrated moisture divergence | kg m**-2 s**-1 | time, latitude, longitude |
| `mean_wave_direction` | Mean wave direction | Degree true | time, latitude, longitude |
| `mean_wave_direction_of_first_swell_partition` | Mean wave direction of first swell partition | degrees | time, latitude, longitude |
| `mean_wave_direction_of_second_swell_partition` | Mean wave direction of second swell partition | degrees | time, latitude, longitude |
| `mean_wave_direction_of_third_swell_partition` | Mean wave direction of third swell partition | degrees | time, latitude, longitude |
| `mean_wave_period` | Mean wave period | s | time, latitude, longitude |
| `mean_wave_period_based_on_first_moment` | Mean wave period based on first moment | s | time, latitude, longitude |
| `mean_wave_period_based_on_first_moment_for_swell` | Mean wave period based on first moment for swell | s | time, latitude, longitude |
| `mean_wave_period_based_on_first_moment_for_wind_waves` | Mean wave period based on first moment for wind waves | s | time, latitude, longitude |
| `mean_wave_period_based_on_second_moment_for_swell` | Mean wave period based on second moment for swell | s | time, latitude, longitude |
| `mean_wave_period_based_on_second_moment_for_wind_waves` | Mean wave period based on second moment for wind waves | s | time, latitude, longitude |
| `mean_wave_period_of_first_swell_partition` | Mean wave period of first swell partition | s | time, latitude, longitude |
| `mean_wave_period_of_second_swell_partition` | Mean wave period of second swell partition | s | time, latitude, longitude |
| `mean_wave_period_of_third_swell_partition` | Mean wave period of third swell partition | s | time, latitude, longitude |
| `mean_zero_crossing_wave_period` | Mean zero-crossing wave period | s | time, latitude, longitude |
| `medium_cloud_cover` | Medium cloud cover | (0 - 1) | time, latitude, longitude |
| `minimum_2m_temperature_since_previous_post_processing` | Minimum temperature at 2 metres since previous post-processing | K | time, latitude, longitude |
| `minimum_total_precipitation_rate_since_previous_post_processing` | Minimum total precipitation rate since previous post-processing | kg m**-2 s**-1 | time, latitude, longitude |
| `minimum_vertical_gradient_of_refractivity_inside_trapping_layer` | Minimum vertical gradient of refractivity inside trapping layer | m**-1 | time, latitude, longitude |
| `model_bathymetry` | Model bathymetry | m | time, latitude, longitude |
| `near_ir_albedo_for_diffuse_radiation` | Near IR albedo for diffuse radiation | (0 - 1) | time, latitude, longitude |
| `near_ir_albedo_for_direct_radiation` | Near IR albedo for direct radiation | (0 - 1) | time, latitude, longitude |
| `normalized_energy_flux_into_ocean` | Normalized energy flux into ocean | dimensionless | time, latitude, longitude |
| `normalized_energy_flux_into_waves` | Normalized energy flux into waves | dimensionless | time, latitude, longitude |
| `normalized_stress_into_ocean` | Normalized stress into ocean | dimensionless | time, latitude, longitude |
| `northward_gravity_wave_surface_stress` | Northward gravity wave surface stress | N m**-2 s | time, latitude, longitude |
| `northward_turbulent_surface_stress` | Northward turbulent surface stress | N m**-2 s | time, latitude, longitude |
| `ocean_surface_stress_equivalent_10m_neutral_wind_direction` | 10 metre wind direction | degrees | time, latitude, longitude |
| `ocean_surface_stress_equivalent_10m_neutral_wind_speed` | 10 metre wind speed | m s**-1 | time, latitude, longitude |
| `ozone_mass_mixing_ratio` | Ozone mass mixing ratio | kg kg**-1 | time, level, latitude, longitude |
| `peak_wave_period` | Peak wave period | s | time, latitude, longitude |
| `period_corresponding_to_maximum_individual_wave_height` | Period corresponding to maximum individual wave height | s | time, latitude, longitude |
| `potential_evaporation` | Potential evaporation | m | time, latitude, longitude |
| `potential_vorticity` | Potential vorticity | K m**2 kg**-1 s**-1 | time, level, latitude, longitude |
| `precipitation_type` | Precipitation type | code table (4.201) | time, latitude, longitude |
| `runoff` | Runoff | m | time, latitude, longitude |
| `sea_ice_cover` | Sea ice area fraction | (0 - 1) | time, latitude, longitude |
| `sea_surface_temperature` | Sea surface temperature | K | time, latitude, longitude |
| `significant_height_of_combined_wind_waves_and_swell` | Significant height of combined wind waves and swell | m | time, latitude, longitude |
| `significant_height_of_total_swell` | Significant height of total swell | m | time, latitude, longitude |
| `significant_height_of_wind_waves` | Significant height of wind waves | m | time, latitude, longitude |
| `significant_wave_height_of_first_swell_partition` | Significant wave height of first swell partition | m | time, latitude, longitude |
| `significant_wave_height_of_second_swell_partition` | Significant wave height of second swell partition | m | time, latitude, longitude |
| `significant_wave_height_of_third_swell_partition` | Significant wave height of third swell partition | m | time, latitude, longitude |
| `skin_reservoir_content` | Skin reservoir content | m of water equivalent | time, latitude, longitude |
| `skin_temperature` | Skin temperature | K | time, latitude, longitude |
| `slope_of_sub_gridscale_orography` | Slope of sub-gridscale orography | ~ | time, latitude, longitude |
| `snow_albedo` | Snow albedo | (0 - 1) | time, latitude, longitude |
| `snow_density` | Snow density | kg m**-3 | time, latitude, longitude |
| `snow_depth` | Snow depth | m of water equivalent | time, latitude, longitude |
| `snow_evaporation` | Snow evaporation | m of water equivalent | time, latitude, longitude |
| `snowfall` | Snowfall | m of water equivalent | time, latitude, longitude |
| `snowmelt` | Snowmelt | m of water equivalent | time, latitude, longitude |
| `soil_temperature_level_1` | Soil temperature level 1 | K | time, latitude, longitude |
| `soil_temperature_level_2` | Soil temperature level 2 | K | time, latitude, longitude |
| `soil_temperature_level_3` | Soil temperature level 3 | K | time, latitude, longitude |
| `soil_temperature_level_4` | Soil temperature level 4 | K | time, latitude, longitude |
| `soil_type` | Soil type | ~ | time, latitude, longitude |
| `specific_cloud_ice_water_content` | Specific cloud ice water content | kg kg**-1 | time, level, latitude, longitude |
| `specific_cloud_liquid_water_content` | Specific cloud liquid water content | kg kg**-1 | time, level, latitude, longitude |
| `specific_humidity` | Specific humidity | kg kg**-1 | time, level, latitude, longitude |
| `standard_deviation_of_filtered_subgrid_orography` | Standard deviation of filtered subgrid orography | m | time, latitude, longitude |
| `standard_deviation_of_orography` | Standard deviation of orography | m | time, latitude, longitude |
| `sub_surface_runoff` | Sub-surface runoff | m | time, latitude, longitude |
| `surface_latent_heat_flux` | Surface latent heat flux | J m**-2 | time, latitude, longitude |
| `surface_net_solar_radiation` | Surface net solar radiation | J m**-2 | time, latitude, longitude |
| `surface_net_solar_radiation_clear_sky` | Surface net solar radiation, clear sky | J m**-2 | time, latitude, longitude |
| `surface_net_thermal_radiation` | Surface net thermal radiation | J m**-2 | time, latitude, longitude |
| `surface_net_thermal_radiation_clear_sky` | Surface net thermal radiation, clear sky | J m**-2 | time, latitude, longitude |
| `surface_pressure` | Surface pressure | Pa | time, latitude, longitude |
| `surface_runoff` | Surface runoff | m | time, latitude, longitude |
| `surface_sensible_heat_flux` | Surface sensible heat flux | J m**-2 | time, latitude, longitude |
| `surface_solar_radiation_downward_clear_sky` | Surface solar radiation downward clear-sky | J m**-2 | time, latitude, longitude |
| `surface_solar_radiation_downwards` | Surface solar radiation downwards | J m**-2 | time, latitude, longitude |
| `surface_thermal_radiation_downward_clear_sky` | Surface thermal radiation downward clear-sky | J m**-2 | time, latitude, longitude |
| `surface_thermal_radiation_downwards` | Surface thermal radiation downwards | J m**-2 | time, latitude, longitude |
| `temperature` | Temperature | K | time, level, latitude, longitude |
| `temperature_of_snow_layer` | Temperature of snow layer | K | time, latitude, longitude |
| `toa_incident_solar_radiation` | TOA incident solar radiation | J m**-2 | time, latitude, longitude |
| `top_net_solar_radiation` | Top net solar radiation | J m**-2 | time, latitude, longitude |
| `top_net_solar_radiation_clear_sky` | Top net solar radiation, clear sky | J m**-2 | time, latitude, longitude |
| `top_net_thermal_radiation` | Top net thermal radiation | J m**-2 | time, latitude, longitude |
| `top_net_thermal_radiation_clear_sky` | Top net thermal radiation, clear sky | J m**-2 | time, latitude, longitude |
| `total_cloud_cover` | Total cloud cover | (0 - 1) | time, latitude, longitude |
| `total_column_cloud_ice_water` | Total column cloud ice water | kg m**-2 | time, latitude, longitude |
| `total_column_cloud_liquid_water` | Total column cloud liquid water | kg m**-2 | time, latitude, longitude |
| `total_column_ozone` | Total column ozone | kg m**-2 | time, latitude, longitude |
| `total_column_rain_water` | Total column rain water | kg m**-2 | time, latitude, longitude |
| `total_column_snow_water` | Total column snow water | kg m**-2 | time, latitude, longitude |
| `total_column_supercooled_liquid_water` | Total column supercooled liquid water | kg m**-2 | time, latitude, longitude |
| `total_column_water` | Total column water | kg m**-2 | time, latitude, longitude |
| `total_column_water_vapour` | Total column vertically-integrated water vapour | kg m**-2 | time, latitude, longitude |
| `total_precipitation` | Total precipitation | m | time, latitude, longitude |
| `total_sky_direct_solar_radiation_at_surface` | Total sky direct solar radiation at surface | J m**-2 | time, latitude, longitude |
| `total_totals_index` | Total totals index | K | time, latitude, longitude |
| `trapping_layer_base_height` | Trapping layer base height | m | time, latitude, longitude |
| `trapping_layer_top_height` | Trapping layer top height | m | time, latitude, longitude |
| `type_of_high_vegetation` | Type of high vegetation | ~ | time, latitude, longitude |
| `type_of_low_vegetation` | Type of low vegetation | ~ | time, latitude, longitude |
| `u_component_of_wind` | U component of wind | m s**-1 | time, level, latitude, longitude |
| `u_component_stokes_drift` | U-component stokes drift | m s**-1 | time, latitude, longitude |
| `uv_visible_albedo_for_diffuse_radiation` | UV visible albedo for diffuse radiation | (0 - 1) | time, latitude, longitude |
| `uv_visible_albedo_for_direct_radiation` | UV visible albedo for direct radiation | (0 - 1) | time, latitude, longitude |
| `v_component_of_wind` | V component of wind | m s**-1 | time, level, latitude, longitude |
| `v_component_stokes_drift` | V-component stokes drift | m s**-1 | time, latitude, longitude |
| `vertical_integral_of_divergence_of_cloud_frozen_water_flux` | Vertical integral of divergence of cloud frozen water flux | kg m**-2 s**-1 | time, latitude, longitude |
| `vertical_integral_of_divergence_of_cloud_liquid_water_flux` | Vertical integral of divergence of cloud liquid water flux | kg m**-2 s**-1 | time, latitude, longitude |
| `vertical_integral_of_divergence_of_geopotential_flux` | Vertical integral of divergence of geopotential flux | W m**-2 | time, latitude, longitude |
| `vertical_integral_of_divergence_of_kinetic_energy_flux` | Vertical integral of divergence of kinetic energy flux | W m**-2 | time, latitude, longitude |
| `vertical_integral_of_divergence_of_mass_flux` | Vertical integral of divergence of mass flux | kg m**-2 s**-1 | time, latitude, longitude |
| `vertical_integral_of_divergence_of_moisture_flux` | Vertical integral of divergence of moisture flux | kg m**-2 s**-1 | time, latitude, longitude |
| `vertical_integral_of_divergence_of_ozone_flux` | Vertical integral of divergence of ozone flux | kg m**-2 s**-1 | time, latitude, longitude |
| `vertical_integral_of_divergence_of_thermal_energy_flux` | Vertical integral of divergence of thermal energy flux | W m**-2 | time, latitude, longitude |
| `vertical_integral_of_divergence_of_total_energy_flux` | Vertical integral of divergence of total energy flux | W m**-2 | time, latitude, longitude |
| `vertical_integral_of_eastward_cloud_frozen_water_flux` | Vertical integral of eastward cloud frozen water flux | kg m**-1 s**-1 | time, latitude, longitude |
| `vertical_integral_of_eastward_cloud_liquid_water_flux` | Vertical integral of eastward cloud liquid water flux | kg m**-1 s**-1 | time, latitude, longitude |
| `vertical_integral_of_eastward_geopotential_flux` | Vertical integral of eastward geopotential flux | W m**-1 | time, latitude, longitude |
| `vertical_integral_of_eastward_heat_flux` | Vertical integral of eastward heat flux | W m**-1 | time, latitude, longitude |
| `vertical_integral_of_eastward_kinetic_energy_flux` | Vertical integral of eastward kinetic energy flux | W m**-1 | time, latitude, longitude |
| `vertical_integral_of_eastward_mass_flux` | Vertical integral of eastward mass flux | kg m**-1 s**-1 | time, latitude, longitude |
| `vertical_integral_of_eastward_ozone_flux` | Vertical integral of eastward ozone flux | kg m**-1 s**-1 | time, latitude, longitude |
| `vertical_integral_of_eastward_total_energy_flux` | Vertical integral of eastward total energy flux | W m**-1 | time, latitude, longitude |
| `vertical_integral_of_eastward_water_vapour_flux` | Vertical integral of eastward water vapour flux | kg m**-1 s**-1 | time, latitude, longitude |
| `vertical_integral_of_energy_conversion` | Vertical integral of energy conversion | W m**-2 | time, latitude, longitude |
| `vertical_integral_of_kinetic_energy` | Vertical integral of kinetic energy | J m**-2 | time, latitude, longitude |
| `vertical_integral_of_mass_of_atmosphere` | Vertical integral of mass of atmosphere | kg m**-2 | time, latitude, longitude |
| `vertical_integral_of_mass_tendency` | Vertical integral of mass tendency | kg m**-2 s**-1 | time, latitude, longitude |
| `vertical_integral_of_northward_cloud_frozen_water_flux` | Vertical integral of northward cloud frozen water flux  | kg m**-1 s**-1 | time, latitude, longitude |
| `vertical_integral_of_northward_cloud_liquid_water_flux` | Vertical integral of northward cloud liquid water flux | kg m**-1 s**-1 | time, latitude, longitude |
| `vertical_integral_of_northward_geopotential_flux` | Vertical integral of northward geopotential flux | W m**-1 | time, latitude, longitude |
| `vertical_integral_of_northward_heat_flux` | Vertical integral of northward heat flux | W m**-1 | time, latitude, longitude |
| `vertical_integral_of_northward_kinetic_energy_flux` | Vertical integral of northward kinetic energy flux | W m**-1 | time, latitude, longitude |
| `vertical_integral_of_northward_mass_flux` | Vertical integral of northward mass flux | kg m**-1 s**-1 | time, latitude, longitude |
| `vertical_integral_of_northward_ozone_flux` | Vertical integral of northward ozone flux | kg m**-1 s**-1 | time, latitude, longitude |
| `vertical_integral_of_northward_total_energy_flux` | Vertical integral of northward total energy flux | W m**-1 | time, latitude, longitude |
| `vertical_integral_of_northward_water_vapour_flux` | Vertical integral of northward water vapour flux | kg m**-1 s**-1 | time, latitude, longitude |
| `vertical_integral_of_potential_and_internal_energy` | Vertical integral of potential+internal energy | J m**-2 | time, latitude, longitude |
| `vertical_integral_of_potential_internal_and_latent_energy` | Vertical integral of potential+internal+latent energy | J m**-2 | time, latitude, longitude |
| `vertical_integral_of_temperature` | Vertical integral of temperature | K kg m**-2 | time, latitude, longitude |
| `vertical_integral_of_thermal_energy` | Vertical integral of thermal energy | J m**-2 | time, latitude, longitude |
| `vertical_integral_of_total_energy` | Vertical integral of total energy | J m**-2 | time, latitude, longitude |
| `vertical_velocity` | Vertical velocity | Pa s**-1 | time, level, latitude, longitude |
| `vertically_integrated_moisture_divergence` | Vertically integrated moisture divergence | kg m**-2 | time, latitude, longitude |
| `volumetric_soil_water_layer_1` | Volumetric soil water layer 1 | m**3 m**-3 | time, latitude, longitude |
| `volumetric_soil_water_layer_2` | Volumetric soil water layer 2 | m**3 m**-3 | time, latitude, longitude |
| `volumetric_soil_water_layer_3` | Volumetric soil water layer 3 | m**3 m**-3 | time, latitude, longitude |
| `volumetric_soil_water_layer_4` | Volumetric soil water layer 4 | m**3 m**-3 | time, latitude, longitude |
| `wave_spectral_directional_width` | Wave spectral directional width | radians | time, latitude, longitude |
| `wave_spectral_directional_width_for_swell` | Wave spectral directional width for swell | radians | time, latitude, longitude |
| `wave_spectral_directional_width_for_wind_waves` | Wave spectral directional width for wind waves | radians | time, latitude, longitude |
| `wave_spectral_kurtosis` | Wave spectral kurtosis | dimensionless | time, latitude, longitude |
| `wave_spectral_peakedness` | Wave spectral peakedness | dimensionless | time, latitude, longitude |
| `wave_spectral_skewness` | Wave Spectral Skewness | dimensionless | time, latitude, longitude |
| `zero_degree_level` | 0 degrees C isothermal level (atm) | m | time, latitude, longitude |

Units are written the way GRIB writes them: `m s**-1` is metres per second.

## License and attribution

ERA5 is released under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/legalcode). Credit it as:

> Contains modified Copernicus Climate Change Service (C3S) information. ERA5 is produced by ECMWF for C3S; the ARCO-ERA5 Zarr conversion is by Google Research. Neither the European Commission nor ECMWF is responsible for any use that may be made of the Copernicus information or data it contains.

Cite the dataset:

- [ERA5 hourly data on single levels from 1940 to present](https://cds.climate.copernicus.eu/datasets/reanalysis-era5-single-levels), DOI [10.24381/cds.adbb2d47](https://doi.org/10.24381/cds.adbb2d47)
- [ERA5 hourly data on pressure levels from 1940 to present](https://cds.climate.copernicus.eu/datasets/reanalysis-era5-pressure-levels), DOI [10.24381/cds.bd0915c6](https://doi.org/10.24381/cds.bd0915c6)

Before 2 July 2025 the Copernicus data stores licensed ERA5 under the
[Licence to use Copernicus Products](https://cds.climate.copernicus.eu/api/v2/terms/static/licence-to-use-copernicus-products.pdf). ECMWF [replaced it with CC BY
4.0](https://forum.ecmwf.int/t/cc-by-licence-to-replace-licence-to-use-copernicus-products-on-02-july-2025/13464) on that date. The ARCO-ERA5 README still points at the old licence.

## Where the data comes from

ECMWF produces ERA5 for the Copernicus Climate Change Service. Google Research converted it
to Zarr in [ARCO-ERA5](https://github.com/google-research/arco-era5) and serves the stores from the public bucket
`gcp-public-data-arco-era5`, which is not requester-pays. This catalog links the store in
place. It hosts only the metadata, the thumbnail and a small colour-mapped preview COG of
one field at one time (2 metre temperature, 2025-07-15 12:00 UTC).

## How this catalog stays current

A daily job reads this store's `.zattrs` and the checksum of its `.zmetadata`. When the time
range or the variables change, it rebuilds this collection and publishes the new metadata.
See the [catalog README](../../README.md#how-this-catalog-stays-current).
