# FIRELINE AI — Dataset & Feature Audit (`DATASET_AND_FEATURE_AUDIT.md`)

## 1. Datasets Inventory

| Dataset | Location | Contents & Role | Real vs Synthetic Provenance |
|---|---|---|---|
| **Nilgiris Real DEM & WorldCover Grid** | `data/processed/nilgiris/grid.npz` | 64×64 (`4,096` cells @ `100 m`, `EPSG:32643`) elevation (`1806.6–2626.7 m`), slope, WorldCover land cover, weather | **Real Open Geospatial Data** (Copernicus DEM GLO-30 + ESA WorldCover 2021 + Open-Meteo). **No historical fire labels (`ignitions`).** |
| **Nilgiris District Overview** | `data/processed/nilgiris_district/district_overview.json` | `171×116 @ 500 m`, 298 places, 1,423 roads, 2,215 waterways, 305 accommodations | **Real OpenStreetMap + DEM + WorldCover**. |
| **Synthetic Training Grid & History** | `data/clean/grid.npz`, `data/raw/history.csv` | 64×64 grid (`3,770` flammable cells, `499` synthetic positives, `base_rate = 0.1324`) | **Synthetic Demonstration Data** (`real_world_accuracy_claimed: false`). |

## 2. Feature Alignment & Sanitization
- **Model 01 Features (`STATIC_FEATURES`):** `elevation`, `slope`, `vegetation_density`, `vegetation_type`, `fuel_load`, `moisture`, `dist_road_m` + dynamic weather (`temperature`, `humidity`, `wind_speed`, `wind_exposure`).
- **Model 02 Features (`MODEL_02_FEATURES`):** `physics_prob`, `arrival_norm`, `nbr_burn_3x3`, `nbr_burn_5x5`, `slope`, `veg_density`, `fuel_avail`, `moisture`, `wind_speed_ms`, `wind_align_cos`, `temp_c`, `humidity_pct`, `horizon_steps`.
- **Sanitization Guarantee:** Non-finite (`NaN`/`Inf`) cell inputs are automatically imputed using training medians (`Model 01`) or finite defaults (`Model 02`) and tracked in `sanitized_feature_count`; invalid weather bounds (`humidity < 0` or `> 100`, `speed_ms < 0`, non-finite scalars) raise explicit HTTP `422` errors.
