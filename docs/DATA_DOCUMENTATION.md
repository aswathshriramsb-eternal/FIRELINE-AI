# FIRELINE AI — Data Documentation & Provenance

## 1. Dataset Inventory

| Dataset | Source | Licence | Resolution | CRS | Local Status |
|---|---|---|---|---|---|
| **Copernicus DEM GLO-30** | ESA / Airbus via AWS Open Data | Copernicus DEM Licence | 30 m (1 arc-sec) | `EPSG:4326` → `EPSG:32643` | **Cached offline** |
| **ESA WorldCover 2021 v200** | European Space Agency | CC BY 4.0 | 10 m (`20 m` district / `10 m` study area) | `EPSG:4326` → `EPSG:32643` | **Cached offline** |
| **OpenStreetMap (Nilgiris Rel. 448985)** | Overpass / Nominatim | ODbL | Vector (`298` places, `1,423` roads, `2,215` water, `305` accom.) | `EPSG:4326` | **Cached offline** |
| **Open-Meteo Hourly Weather** | Open-Meteo (ECMWF/GFS NWP) | CC BY 4.0 | Point (`11.382°N, 76.742°E`), 48 h | `EPSG:4326` | **Cached offline** |
| **NASA FIRMS Active/Historical Fire** | NASA EOSDIS | NASA Open Data | 375 m / 1 km | `EPSG:4326` | **Not downloaded** *(free `MAP_KEY` required)* |
| **Copernicus Data Space (Sentinel-2)** | ESA CDSE | Copernicus Open | 10–20 m | UTM 43N | **Not downloaded** *(OAuth required)* |
| **Synthetic Stand-in History** | `generate_data.py` | Project Demo | 64×64 | Local | **Demo only** *(separate `Synthetic` mode)* |

## 2. Provenance Classification

- **Actual Source Data:** Elevation (Copernicus DEM), Land Cover & Built-up Footprints (ESA WorldCover 2021), District Boundary / Roads / Towns / Waterways / Accommodations (OpenStreetMap), Hourly Temp/RH/Wind (Open-Meteo).
- **Derived Geographical Data:** Slope (`°`), Aspect (`°`), Topographic Position Index (`m`), Terrain Wind Exposure (`×`), Fractional Vegetation Density (`0–1`).
- **Estimated / Assumed Proxies:**
  - `fuel_load`: Normalized `[0–1]` index from ESA WorldCover class weight × fractional cover (not field-measured `kg/m²`).
  - `moisture`: Estimated from Open-Meteo relative humidity, vegetation density, and elevation (not satellite NDMI live fuel moisture).
  - `dist_road`: Built-up proximity proxy in `grid.npz`.
- **Unavailable (Marked `N/A`):** `Plantation` (merged inside ESA WorldCover classes), `Resorts` (`0` OSM records), `Lodges` (`0` OSM records), `Public Infrastructure` (no district shapefile), real Nilgiris historical fire labels (NASA FIRMS pending).

## 3. Preprocessing & Validation
- All rasters are reprojected to **`EPSG:32643`** (`UTM Zone 43N`) via `rasterio.warp.reproject` (`bilinear` for DEM, `nearest`/`mode` for WorldCover), clipped to exact `100 m` (simulation) or `500 m` (district overview) grids, with NoData tracked via `data_confidence` (`1.0` across all `4,096` Ooty–Coonoor cells; `0.0 m` CRS round-trip error).
