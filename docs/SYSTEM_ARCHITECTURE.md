# FIRELINE AI — System Architecture

## 1. End-to-End Dataflow Diagram

```mermaid
flowchart LR
    subgraph Sources["Real Public Geospatial Sources (Cached Offline)"]
        DEM["Copernicus DEM GLO-30 (30 m)"]
        WC["ESA WorldCover 2021 (10 m)"]
        OSM["OpenStreetMap (Boundary, Roads, Water, Places, Accom.)"]
        WX["Open-Meteo Hourly Weather"]
    end

    subgraph Geo["Geospatial Pipeline (backend/geospatial/)"]
        DL["district_loader.py + data_loader.py"]
        RP["raster_processor.py + coordinate_transform.py (EPSG:32643)"]
        AE["area_extractor.py (Dynamic 64×64 @ 100 m)"]
    end

    subgraph Core["Simulation & AI Core (backend/core/ & backend/predictive/)"]
        VF["VirtualForest (4,096 cells)"]
        ENG["FireSimulationEngine (10-min CA)"]
        AG["Agents & Planners (Baseline / Optimised)"]
        AI["PredictiveAIService (Ignition + Spread + Vulnerability)"]
        SES["TwinSession (Single Source of Truth)"]
    end

    subgraph UI["Command Centre (React + R3F + Plotly)"]
        API["FastAPI (backend/api/main.py)"]
        DIST["DistrictExplorer3D (Multi-Scale LOD + LineSegments + InstancedMesh)"]
        SIM3D["Scene3D (Terrain + Forest + Fire/Smoke + Agents + Risk)"]
        DASH["AnalyticsPanel + CompareView + DataSourcesView"]
    end

    DEM & WC & OSM & WX --> DL --> RP --> AE
    AE --> VF --> ENG --> SES
    AG --> ENG
    ENG --> AI
    SES & AI --> API --> DIST & SIM3D & DASH
```

## 2. Backend Architecture
- **`backend/geospatial/`**: `coordinate_transform.py` (`EPSG:4326 ↔ EPSG:32643`), `data_loader.py`, `district_loader.py`, `raster_processor.py`, `terrain_processor.py`, `vegetation_processor.py`, `grid_mapper.py`, `area_extractor.py`, `validation.py`.
- **`backend/core/`**: `config.py`, `forest.py` (`VirtualForest`), `environment.py` (`EnvironmentTimeline`, `WeatherOverrides`), `fire_engine.py` (`FireSimulationEngine`), `agents.py` (`FireUnit`, `plan_baseline`, `plan_assign_only`, `plan_optimised`), `session.py` (`TwinSession`), `compare.py`.
- **`backend/predictive/`**: `ignition_model.py`, `spread_forecaster.py`, `vulnerability.py`, `service.py` — strictly read-only over `FireSimulationEngine` clones.
- **`backend/api/main.py`**: FastAPI REST API + in-memory byte cache for `district_overview.json` + static serving of `frontend/dist/`.

## 3. Frontend Architecture
- **`frontend/src/env/`**: Pure TypeScript numerical environmental grid & layer ramps (`EnvGridStore`, `propertyCalc.ts`, `terrainMapper.ts`).
- **`frontend/src/layers/layerRegistry.ts`**: Centralized 5-category layer registry (`terrain`, `environmental`, `infrastructure`, `accommodation`, `fireline`).
- **`frontend/src/components/twin3d/`**: `DistrictExplorer3D.tsx` (District/Regional/Local LOD), `Scene3D.tsx`, `TerrainMesh.tsx`, `ForestInstances.tsx`, `FireAndSmoke3D.tsx`, `PredictionOverlay3D.tsx`, `Agents3D.tsx`.
- **Lazy-loaded views:** `AIPredictionsView.tsx`, `AnalyticsPanel.tsx`, `CompareView.tsx`, `DataSourcesView.tsx`.
