# FIRELINE AI — Sample Demonstration Dataset (`data/sample_dataset/`)

**Notice:** All files in this directory are **clearly labelled synthetic sample datasets** generated deterministically (`seed=2026`) to match FIRELINE AI's `64 × 64` (`100 m`, `6.4 km × 6.4 km`, `10-min` interval) specification. They must never be presented as real satellite or field observations.

## Files Included

| File | Records | Format & Schema |
|---|---|---|
| `sample_terrain.csv` | `4,096` rows (`64×64`) | `x, y, elevation (m), elev_unit, slope_deg, moisture_pct, dist_road_m, data_source` |
| `sample_vegetation.json` | `4,096` objects | `x, y, veg_type, veg_name, density, fuel_load, asset, data_source` |
| `sample_weather.csv` | `144` rows (`24 h @ 10 min`) | `step, time_min, timestamp, wind_speed_ms, wind_dir_deg, temp_c, humidity_pct, data_source` |
| `sample_ignition_history.csv` | `60` rows | `date, x, y, lat, lon, cause, confidence, is_sample_synthetic` |
| `sample_firms_hotspots.csv` | `12` rows | `latitude, longitude, acq_date, acq_time, satellite, confidence, frp, is_sample_synthetic` |
| `sample_alerts.json` | `3` objects | Payload schema compatible with `POST /api/alerts` (`FIRELINE-ALERT`) |
