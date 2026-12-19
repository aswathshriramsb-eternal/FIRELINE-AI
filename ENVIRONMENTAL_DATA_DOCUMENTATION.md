# FIRELINE AI — Environmental Data Documentation (`ENVIRONMENTAL_DATA_DOCUMENTATION.md`)

1. **Copernicus DEM GLO-30 (AWS Open Data):**
   - *Spatial Resolution:* `30 m` (1 arc-sec), reprojected to `EPSG:32643` and aggregated to `100 m` `64×64` simulation grid (`1806.58–2626.71 m`) and `500 m` district grid (`26.7–2554.6 m`).
   - *Classification:* Actual remotely sensed Digital Surface Model; zero invalid/NaN pixels (`nilgiris_data_quality_report.json` `PASS`).
2. **ESA WorldCover 2021 v200 (CC BY 4.0):**
   - *Spatial Resolution:* `10 m` (`100` source pixels per `100 m` simulation cell).
   - *Study Area Distribution:* Tree cover `2,273`, Grassland `1,367`, Cropland `201`, Built-up `253`, Bare/sparse `1`, Water `1`.
3. **OpenStreetMap (ODbL, Rel `448985`):**
   - *Coverage:* `298` places, `1,423` roads (`42` study road segments analysed in Model 09), `2,215` waterways, `305` accommodations (`nilgiris_district/district_overview.json`).
4. **Open-Meteo Hourly NWP (Non-Commercial Free Tier, Cached Offline):**
   - *Variables:* Wind speed/direction, 2 m air temperature, relative humidity interpolated to 10-min simulation steps.
5. **Fuel Dryness Proxy vs Dead-Fuel Moisture Limitation:**
   - Live Sentinel-2 NDVI/NDMI and field gravimetric LFMC samples are unavailable offline; `Model 06` explicitly labels its output as a **relative VPD/RH dryness proxy** (`mean_fuel_dryness: 0.328`), not measured dead-fuel moisture.
