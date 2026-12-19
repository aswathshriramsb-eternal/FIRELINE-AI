# FIRELINE AI — Nilgiris Real-World Digital Twin Integration

## 1. Study Area Definition

| Property | Value |
|---|---|
| Region | **Ooty–Coonoor Forest & Ghat Corridor**, Nilgiris District, Tamil Nadu, India |
| Center (`EPSG:4326`) | `11.3820° N, 76.7420° E` |
| WGS 84 Bounding Box | Latitude `[11.35300, 11.41120]`, Longitude `[76.71269, 76.77167]` |
| Metric CRS | `EPSG:32643` (WGS 84 / UTM zone 43N) |
| Simulation Grid | `64 × 64` (**4,096 cells**), **`100 m × 100 m`** per cell (**`6.4 km × 6.4 km` = `40.96 km²`**) |
| Real Elevation Range | **`1,806.58 m – 2,626.71 m`** (mean `2,127.78 m`, capturing Doddabetta ridge & Ketti Valley slopes) |
| Real Slope Range | **`0.32° – 40.14°`** (mean `13.44°`) |

**Why this study area:** It fits cleanly within the `6.4 × 6.4 km` PS1 simulation grid while capturing steep Western Ghats relief, dense montane forest, grasslands, tea/cropland edges, and real built-up settlements (Ooty/Ketti/Coonoor corridor).

## 2. Dataset Inventory

Saved machine-readably at [dataset_inventory.json](file:///d:/OneDrive/Documents/fireline/data/metadata/dataset_inventory.json).

| Dataset | Source | Resolution | Status | Intended Use |
|---|---|---|---|---|
| **Copernicus DEM GLO-30 (DSM)** | ESA / Airbus via AWS Open Data | ~30 m (1") | **Downloaded (340 KB clip)** | Real 3D terrain mesh, elevation, slope, aspect, TPI, wind exposure |
| **ESA WorldCover 2021 v200** | European Space Agency via AWS Open Data | 10 m | **Downloaded (117 KB clip)** | Real land-cover classes (`409,600` sub-pixels aggregated), vegetation density, built-up assets |
| **Open-Meteo Hourly Weather** | Open-Meteo (ECMWF/GFS NWP) | ~9–11 km | **Downloaded (2.1 KB JSON)** | Real temp, relative humidity, wind speed/direction interpolated to 10-min steps |
| USGS EarthExplorer (SRTM/Landsat) | USGS | 30 m | Not downloaded *(auth required)* | Alternative DEM / multispectral reference |
| Copernicus Data Space (Sentinel-2) | ESA CDSE | 10–20 m | Not downloaded *(OAuth required)* | Future live NDVI/NDMI moisture upgrade |
| NASA FIRMS Active/Historical Fire | NASA EOSDIS | 375 m / 1 km | Not downloaded *(free `MAP_KEY` required)* | Real historical wildfire detections for ML ignition retraining |
| TN Forest Fire Control Centre | Gov. of Tamil Nadu | Division / beat | Reference portal *(no open bulk API)* | Regional wildfire statistics & season context |

## 3. Data Provenance & Honest Limitations

| Layer | Provenance |
|---|---|
| Elevation | **REAL** — Copernicus DEM GLO-30 |
| Slope, Aspect, TPI | **DERIVED** — finite differences over real 100 m UTM DEM |
| Land Cover & Vegetation Density | **REAL** — ESA WorldCover 2021 (`10×10 = 100` real 10 m pixels per 100 m cell) |
| Ambient Weather | **REAL** — Open-Meteo operational NWP interpolated via u/v wind vectors |
| Fuel Load | **ASSUMED PROXY** — normalized `[0–1]` index from ESA WorldCover class weights × cover fraction |
| Fuel Moisture | **ESTIMATED PROXY** — derived from real Open-Meteo RH, canopy density, and elevation (not satellite live moisture) |
| Ignition Risk (Nilgiris mode) | **TRANSPARENT HEURISTIC** — NASA FIRMS `MAP_KEY` not configured, so no fake historical ignition labels are fabricated |
| Road Accessibility | Built-up settlement proximity proxy until OpenStreetMap road vectors are integrated |

## 4. Data Quality Report

Full report: [nilgiris_data_quality_report.json](file:///d:/OneDrive/Documents/fireline/data/reports/nilgiris_data_quality_report.json)

- **Status:** `PASS` (`0` issues)
- **Total cells:** `4,096` (`64 × 64`)
- **Mean / min data confidence:** **`1.0` (`100%` valid DEM & WorldCover coverage)**
- **CRS round-trip max error (`EPSG:32643 ↔ EPSG:4326`):** **`0.0 m`**
- **ESA WorldCover breakdown:** `2,273` Tree cover (`55.5%`), `1,367` Grassland (`33.4%`), `253` Built-up (`6.2%`), `201` Cropland/tea (`4.9%`), `1` Bare/sparse, `1` Permanent water.

## 5. Run Offline Anytime

```bash
# Re-run geospatial acquisition/preprocessing (uses cached data/raw/nilgiris/* offline!)
python -m backend.geospatial.run_pipeline

# Start the live Digital Twin (defaults to REAL Nilgiris; toggleable to Synthetic in header)
python -m uvicorn backend.api.main:app --host 127.0.0.1 --port 8005
```
