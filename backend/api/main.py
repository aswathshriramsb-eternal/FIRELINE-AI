"""FastAPI server exposing the live FIRELINE AI Wildfire Digital Twin."""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import httpx
import numpy as np
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from backend.core.compare import compare_batch, compare_single_seed
from backend.core.config import DATA_CLEAN_DIR, OUTPUTS_DIR, ROOT_DIR
from backend.core.environment import EnvironmentTimeline, WeatherOverrides
from backend.core.forest import VirtualForest
from backend.core.risk_model import FireRiskModel
from backend.core.session import TwinSession
from backend.geospatial.area_extractor import SELECTED_PROC_DIR, extract_simulation_area
from backend.geospatial.district_loader import DISTRICT_PROC_DIR, fetch_local_buildings_and_roads
from backend.geospatial.grid_mapper import PROCESSED_NILGIRIS_DIR
from backend.geospatial.vegetation_processor import ESA_WORLDCOVER_CLASSES
from backend.predictive.ignition_model import IgnitionRiskPredictor
from backend.predictive.service import PredictiveAIService

app = FastAPI(title="FIRELINE AI – Autonomous Wildfire Digital Twin", version="2.0.0")


def _parse_cors_origins() -> list[str]:
    raw = os.environ.get("CORS_ORIGINS", "*").strip()
    if not raw or raw == "*":
        return ["*"]
    return [o.strip().rstrip("/") for o in raw.split(",") if o.strip()]


app.add_middleware(
    CORSMiddleware,
    allow_origins=_parse_cors_origins(),
    allow_methods=["*"],
    allow_headers=["*"],
)

NILGIRIS_AVAILABLE = (PROCESSED_NILGIRIS_DIR / "grid.npz").exists()
ACTIVE_DATASET: str = "nilgiris" if NILGIRIS_AVAILABLE else "synthetic"
GEO_EXTRA: dict[str, Any] = {}


def _load_dataset_bundle(dataset_id: str) -> None:
    global ACTIVE_DATASET, BASE_FOREST, TIMELINE, RISK_MODEL, SESSION, PREDICTIVE_AI, GEO_EXTRA
    if dataset_id in ("nilgiris", "nilgiris_selected") and (NILGIRIS_AVAILABLE or (SELECTED_PROC_DIR / "grid.npz").exists()):
        base_dir = SELECTED_PROC_DIR if dataset_id == "nilgiris_selected" and (SELECTED_PROC_DIR / "grid.npz").exists() else PROCESSED_NILGIRIS_DIR
        grid_p = base_dir / "grid.npz"
        wx_p = base_dir / "weather.npz"
        risk_p = base_dir / "risk_maps.npz"
        meta_p = base_dir / "nilgiris_meta.json"
        rep_p = ROOT_DIR / "data" / "reports" / "nilgiris_data_quality_report.json"
        inv_p = ROOT_DIR / "data" / "metadata" / "dataset_inventory.json"
        raw_g = np.load(grid_p)
        meta = json.loads(meta_p.read_text(encoding="utf-8")) if meta_p.exists() else {}
        qual = json.loads(rep_p.read_text(encoding="utf-8")) if rep_p.exists() else {}
        inv = json.loads(inv_p.read_text(encoding="utf-8")) if inv_p.exists() else {}
        GEO_EXTRA = {
            "dataset_id": dataset_id,
            "is_real_dem": True,
            "meta": meta,
            "quality_report": qual,
            "inventory": inv,
            "lat": np.round(raw_g["lat"], 6).ravel().tolist(),
            "lon": np.round(raw_g["lon"], 6).ravel().tolist(),
            "utm_e": np.round(raw_g["utm_e"], 1).ravel().tolist(),
            "utm_n": np.round(raw_g["utm_n"], 1).ravel().tolist(),
            "land_cover_code": raw_g["land_cover_code"].ravel().tolist(),
            "data_confidence": np.round(raw_g["data_confidence"], 3).ravel().tolist(),
        }
        BASE_FOREST = VirtualForest.from_clean_grid(grid_p)
        TIMELINE = EnvironmentTimeline(wx_p)
        RISK_MODEL = FireRiskModel(risk_path=risk_p, report_path=base_dir / "no_ml_report.json")
        firms_state = "FIRMS MAP_KEY configured" if os.environ.get("NASA_FIRMS_MAP_KEY", "").strip() else "FIRMS MAP_KEY pending"
        RISK_MODEL.model_label = f"Transparent Heuristic (Copernicus DEM + ESA WorldCover; {firms_state})"
        RISK_MODEL.is_heuristic = True
        SESSION = TwinSession(BASE_FOREST, TIMELINE, RISK_MODEL)
        PREDICTIVE_AI = PredictiveAIService(BASE_FOREST, TIMELINE)
        PREDICTIVE_AI.ignition_model = IgnitionRiskPredictor(grid_path=grid_p)
        ACTIVE_DATASET = dataset_id
    else:
        grid_p = DATA_CLEAN_DIR / "grid.npz"
        GEO_EXTRA = {
            "dataset_id": "synthetic",
            "is_real_dem": False,
            "meta": {"title": "Synthetic Stand-in Dataset (Demo)"},
        }
        BASE_FOREST = VirtualForest.from_clean_grid(grid_p)
        TIMELINE = EnvironmentTimeline()
        RISK_MODEL = FireRiskModel()
        SESSION = TwinSession(BASE_FOREST, TIMELINE, RISK_MODEL)
        PREDICTIVE_AI = PredictiveAIService(BASE_FOREST, TIMELINE)
        ACTIVE_DATASET = "synthetic"


# Initialize active dataset at startup (defaults to REAL Nilgiris when processed)
_load_dataset_bundle(ACTIVE_DATASET)


class OverridesPayload(BaseModel):
    wind_speed_ms: float | None = Field(default=None, ge=0.0, le=35.0)
    wind_to_deg: float | None = Field(default=None, ge=0.0, le=360.0)
    temp_c: float | None = Field(default=None, ge=0.0, le=55.0)
    humidity_pct: float | None = Field(default=None, ge=5.0, le=100.0)
    moisture_offset_pct: float = Field(default=0.0, ge=-20.0, le=25.0)


class ResetRequest(BaseModel):
    seed: int | None = Field(default=None, ge=0, le=100000)
    scenario_id: str | None = None
    strategy: str | None = None
    mode: str | None = None
    ignitions: list[list[int]] | None = None
    overrides: OverridesPayload | None = None
    auto_ignite: bool = True


class StepRequest(BaseModel):
    steps: int = Field(default=1, ge=1, le=24)


class IgniteRequest(BaseModel):
    y: int = Field(ge=0, lt=64)
    x: int = Field(ge=0, lt=64)


class ConfigUpdateRequest(BaseModel):
    strategy: str | None = None
    mode: str | None = None
    overrides: OverridesPayload | None = None


class SnapshotRequest(BaseModel):
    label: str = ""


class CompareRequest(BaseModel):
    scenario_id: str = "nominal"
    seed: int = Field(default=7, ge=0, le=100000)
    ignitions: list[list[int]] | None = None
    overrides: OverridesPayload | None = None


class BatchCompareRequest(BaseModel):
    scenario_id: str = "nominal"
    num_seeds: int = Field(default=10, ge=2, le=30)


class DatasetSwitchRequest(BaseModel):
    dataset_id: str


class SelectAreaRequest(BaseModel):
    center_lat: float = Field(ge=11.0, le=12.0)
    center_lon: float = Field(ge=76.0, le=77.5)


def _to_overrides(p: OverridesPayload | None) -> WeatherOverrides | None:
    if p is None:
        return None
    return WeatherOverrides(
        wind_speed_ms=p.wind_speed_ms,
        wind_to_deg=p.wind_to_deg,
        temp_c=p.temp_c,
        humidity_pct=p.humidity_pct,
        moisture_offset_pct=p.moisture_offset_pct,
    )


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "service": "fireline-ai-backend",
        "grid_size": 64,
        "step_min": 10,
        "active_dataset": ACTIVE_DATASET,
    }


@app.get("/api/datasets")
def list_datasets() -> dict[str, Any]:
    return {
        "active": ACTIVE_DATASET,
        "available": [
            {
                "id": "nilgiris",
                "label": "Nilgiris (Ooty–Coonoor · Real DEM & WorldCover)",
                "available": NILGIRIS_AVAILABLE,
                "is_real": True,
            },
            {
                "id": "synthetic",
                "label": "Synthetic Demo Dataset",
                "available": True,
                "is_real": False,
            },
        ],
        "meta": GEO_EXTRA.get("meta", {}),
        "quality_report": GEO_EXTRA.get("quality_report", {}),
    }


@app.post("/api/dataset")
def switch_dataset(req: DatasetSwitchRequest) -> dict[str, Any]:
    if req.dataset_id not in ("nilgiris", "synthetic"):
        raise HTTPException(status_code=400, detail="dataset_id must be 'nilgiris' or 'synthetic'")
    if req.dataset_id == "nilgiris" and not NILGIRIS_AVAILABLE:
        raise HTTPException(status_code=404, detail="Processed Nilgiris data not found; run backend.geospatial.run_pipeline")
    _load_dataset_bundle(req.dataset_id)
    payload = SESSION.state_payload(include_static=True)
    if "static" in payload:
        payload["static"]["geo"] = GEO_EXTRA
    return payload


def _enrich_geo_units(payload: dict[str, Any]) -> dict[str, Any]:
    if ACTIVE_DATASET in ("nilgiris", "nilgiris_selected") and "lat" in GEO_EXTRA:
        lats = GEO_EXTRA["lat"]
        lons = GEO_EXTRA["lon"]
        for u in payload.get("units", []):
            idx = int(u["y"]) * 64 + int(u["x"])
            u["lat"] = float(lats[idx])
            u["lon"] = float(lons[idx])
            if u.get("target"):
                tidx = int(u["target"][0]) * 64 + int(u["target"][1])
                u["target_latlon"] = [float(lats[tidx]), float(lons[tidx])]
    return payload


@app.get("/api/state")
def get_state(include_static: bool = True) -> dict[str, Any]:
    payload = SESSION.state_payload(include_static=include_static)
    if include_static and "static" in payload:
        payload["static"]["geo"] = GEO_EXTRA
    return _enrich_geo_units(payload)


@app.get("/api/cell")
def get_cell(y: int, x: int) -> dict[str, Any]:
    try:
        cell = SESSION.forest.get_cell(y, x)
    except IndexError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    out = {
        **cell.__dict__,
        "ignition_risk": round(float(RISK_MODEL.ignition_norm[y, x]), 3),
        "vulnerability": round(float(RISK_MODEL.vulnerability[y, x]), 3),
        "spread_risk": round(float(SESSION.last_spread_prob[y, x]), 3),
        "priority_risk": round(float(SESSION.last_priority_map[y, x]), 3),
        "dataset_id": ACTIVE_DATASET,
    }
    if ACTIVE_DATASET in ("nilgiris", "nilgiris_selected") and "lat" in GEO_EXTRA:
        idx = y * 64 + x
        lc = int(GEO_EXTRA["land_cover_code"][idx])
        out.update({
            "lat": float(GEO_EXTRA["lat"][idx]),
            "lon": float(GEO_EXTRA["lon"][idx]),
            "utm_e": float(GEO_EXTRA["utm_e"][idx]),
            "utm_n": float(GEO_EXTRA["utm_n"][idx]),
            "land_cover_code": lc,
            "land_cover_name": ESA_WORLDCOVER_CLASSES.get(lc, f"Class {lc}"),
            "data_confidence": float(GEO_EXTRA["data_confidence"][idx]),
            "data_source": "Copernicus DEM GLO-30 + ESA WorldCover 2021 + Open-Meteo (moisture proxy)",
        })
    return out


@app.post("/api/reset")
def reset_sim(req: ResetRequest) -> dict[str, Any]:
    try:
        ign = [(int(p[0]), int(p[1])) for p in req.ignitions] if req.ignitions is not None else None
        return _enrich_geo_units(SESSION.reset(
            seed=req.seed,
            scenario_id=req.scenario_id,
            strategy=req.strategy,
            mode=req.mode,
            ignitions=ign,
            overrides=_to_overrides(req.overrides),
            auto_ignite=req.auto_ignite,
        ))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/step")
def step_sim(req: StepRequest) -> dict[str, Any]:
    return _enrich_geo_units(SESSION.step(steps=req.steps))


@app.post("/api/ignite")
def ignite_cell(req: IgniteRequest) -> dict[str, Any]:
    return _enrich_geo_units(SESSION.ignite_cell(req.y, req.x))


@app.post("/api/config")
def update_config(req: ConfigUpdateRequest) -> dict[str, Any]:
    try:
        return _enrich_geo_units(SESSION.update_config(
            strategy=req.strategy,
            mode=req.mode,
            overrides=_to_overrides(req.overrides),
        ))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/snapshot")
def save_snapshot(req: SnapshotRequest) -> dict[str, Any]:
    snap = SESSION.save_snapshot(label=req.label)
    return {"snapshot": snap, "saved_runs": SESSION.saved_runs}


@app.delete("/api/snapshots")
def clear_snapshots() -> dict[str, Any]:
    SESSION.saved_runs.clear()
    return {"saved_runs": []}


@app.post("/api/compare")
def run_compare(req: CompareRequest) -> dict[str, Any]:
    try:
        ign = [(int(p[0]), int(p[1])) for p in req.ignitions] if req.ignitions else None
        return compare_single_seed(
            base_forest=BASE_FOREST,
            timeline=TIMELINE,
            risk_model=RISK_MODEL,
            scenario_id=req.scenario_id,
            seed=req.seed,
            ignitions=ign,
            overrides=_to_overrides(req.overrides),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/compare/batch")
def run_batch_compare(req: BatchCompareRequest) -> dict[str, Any]:
    try:
        return compare_batch(
            base_forest=BASE_FOREST,
            timeline=TIMELINE,
            risk_model=RISK_MODEL,
            scenario_id=req.scenario_id,
            num_seeds=req.num_seeds,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/benchmark")
def get_benchmark_results() -> dict[str, Any]:
    path = OUTPUTS_DIR / "results.json"
    if not path.exists():
        return {}
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


@app.get("/api/demo/scenario")
def get_demo_scenario() -> dict[str, Any]:
    p = ROOT_DIR / "data" / "scenarios" / "ooty_coonoor_demo.json"
    if not p.exists():
        raise HTTPException(status_code=404, detail="Demo scenario file not found")
    return json.loads(p.read_text(encoding="utf-8"))


# --- Stage 3: Predictive AI & Wildfire Risk Intelligence endpoints (read-only over live sim) ---

@app.get("/api/predict")
def get_predictions(horizon: int = 12, rollouts: int = 6) -> dict[str, Any]:
    return PREDICTIVE_AI.predict(
        engine=SESSION.engine,
        wx=SESSION.current_weather(),
        horizon_steps=max(1, min(24, int(horizon))),
        num_rollouts=max(2, min(16, int(rollouts))),
    )


@app.get("/api/predict/cell")
def get_prediction_cell(y: int, x: int, horizon: int = 12) -> dict[str, Any]:
    if not (0 <= y < 64 and 0 <= x < 64):
        raise HTTPException(status_code=400, detail="Cell coordinates out of bounds")
    return PREDICTIVE_AI.explain_cell(
        engine=SESSION.engine,
        wx=SESSION.current_weather(),
        y=y,
        x=x,
        horizon_steps=max(1, min(24, int(horizon))),
    )


@app.get("/api/predict/evaluate")
def get_prediction_evaluation(scenario_id: str = "nominal") -> dict[str, Any]:
    try:
        rep = PREDICTIVE_AI.build_evaluation_report(BASE_FOREST, scenario_id=scenario_id)
        rep["model_01_artifact_eval"] = _get_model_01().evaluation
        rep["model_02_artifact_eval"] = _get_model_02().evaluation
        return rep
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/predict/compare")
def compare_forecast_vs_actual(horizon: int = 12, rollouts: int = 8) -> dict[str, Any]:
    return PREDICTIVE_AI.compare_forecast_vs_actual(
        engine=SESSION.engine,
        scenario_data=SESSION.scenario_data,
        horizon_steps=max(1, min(24, int(horizon))),
        num_rollouts=max(2, min(16, int(rollouts))),
    )


# --- Step 5: Multi-Scale Nilgiris District Exploration & Simulation Area Selection ---

_DISTRICT_OVERVIEW_BYTES: bytes | None = None


@app.get("/api/district/overview")
def get_district_overview() -> Response:
    global _DISTRICT_OVERVIEW_BYTES
    if _DISTRICT_OVERVIEW_BYTES is None:
        p = DISTRICT_PROC_DIR / "district_overview.json"
        if not p.exists():
            raise HTTPException(status_code=404, detail="District overview not built yet; run backend.geospatial.district_loader")
        _DISTRICT_OVERVIEW_BYTES = p.read_bytes()
    return Response(content=_DISTRICT_OVERVIEW_BYTES, media_type="application/json")


@app.get("/api/district/local")
def get_district_local_features(lat: float, lon: float, radius_m: int = 3600) -> dict[str, Any]:
    return fetch_local_buildings_and_roads(lat, lon, radius_m=max(500, min(6000, int(radius_m))))


@app.post("/api/district/select-area")
def select_simulation_area(req: SelectAreaRequest) -> dict[str, Any]:
    try:
        meta = extract_simulation_area(req.center_lat, req.center_lon)
        _load_dataset_bundle("nilgiris_selected")
        payload = SESSION.state_payload(include_static=True)
        if "static" in payload:
            payload["static"]["geo"] = GEO_EXTRA
        payload["selected_area_meta"] = meta
        return payload
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


from backend.core.intelligence import (
    analyze_evacuation_support,
    analyze_water_resources,
    build_fireline_alert_payload,
    emit_fireline_alert,
    estimate_smoke_dispersion,
    get_satellite_detections,
    run_monte_carlo_ensemble,
    simulate_firebreak_effectiveness,
    sync_firms_detections,
)


class FirebreakRequest(BaseModel):
    fb_y: int = Field(default=32, ge=0, le=63)
    fb_x: int = Field(default=36, ge=0, le=63)
    vertical: bool = True
    half: int = Field(default=6, ge=1, le=20)
    steps: int = Field(default=20, ge=1, le=100)


class MonteCarloRequest(BaseModel):
    n_runs: int = Field(default=8, ge=2, le=24)
    steps: int = Field(default=18, ge=1, le=60)
    base_seed: int = 100


class AlertEmitRequest(BaseModel):
    target_url: str | None = None
    severity: str = "HIGH"
    location_name: str = "Ooty–Coonoor Study Area"
    message: str = "Simulated wildfire perimeter alert from FIRELINE AI."


@app.get("/api/intelligence/satellite")
def api_satellite_detections(live: bool = False) -> dict[str, Any]:
    return get_satellite_detections(live=live)


@app.get("/api/intelligence/smoke")
def api_smoke_dispersion() -> dict[str, Any]:
    wx = SESSION.current_weather()
    return estimate_smoke_dispersion(SESSION.engine.forest, wx)


@app.get("/api/intelligence/water")
def api_water_resources(limit: int = 8) -> dict[str, Any]:
    lat = float(GEO_EXTRA.get("center_lat", 11.3820)) if GEO_EXTRA else 11.3820
    lon = float(GEO_EXTRA.get("center_lon", 76.7420)) if GEO_EXTRA else 76.7420
    return analyze_water_resources(lat, lon, limit=max(1, min(limit, 30)))


@app.get("/api/intelligence/evacuation")
def api_evacuation_support(limit: int = 6) -> dict[str, Any]:
    lat = float(GEO_EXTRA.get("center_lat", 11.3820)) if GEO_EXTRA else 11.3820
    lon = float(GEO_EXTRA.get("center_lon", 76.7420)) if GEO_EXTRA else 76.7420
    wx = SESSION.current_weather()
    return analyze_evacuation_support(lat, lon, wind_to_deg=wx.to_deg, limit=max(1, min(limit, 20)))


@app.post("/api/intelligence/firebreak")
def api_firebreak_sim(req: FirebreakRequest) -> dict[str, Any]:
    wx = SESSION.current_weather()
    return simulate_firebreak_effectiveness(
        SESSION.engine.forest,
        wx,
        ignitions=SESSION.engine.ignitions,
        fb_y=req.fb_y,
        fb_x=req.fb_x,
        vertical=req.vertical,
        half=req.half,
        steps=req.steps,
        seed=SESSION.engine.seed,
    )


@app.post("/api/intelligence/monte-carlo")
def api_monte_carlo(req: MonteCarloRequest) -> dict[str, Any]:
    wx = SESSION.current_weather()
    return run_monte_carlo_ensemble(
        SESSION.engine.forest,
        wx,
        ignitions=SESSION.engine.ignitions,
        n_runs=req.n_runs,
        steps=req.steps,
        base_seed=req.base_seed,
    )


@app.post("/api/alert/emit")
def api_emit_alert(req: AlertEmitRequest) -> dict[str, Any]:
    lat = float(GEO_EXTRA.get("center_lat", 11.3820)) if GEO_EXTRA else 11.3820
    lon = float(GEO_EXTRA.get("center_lon", 76.7420)) if GEO_EXTRA else 76.7420
    payload = build_fireline_alert_payload(
        severity=req.severity,
        location_name=req.location_name,
        latitude=lat,
        longitude=lon,
        affected_zone=f"Nilgiris {ACTIVE_DATASET} 6.4 km Grid",
        message=req.message,
    )
    return emit_fireline_alert(payload, target_url=req.target_url)


from backend.predictive.model_01_ignition import Model01IgnitionService

_MODEL_01_SERVICE: Model01IgnitionService | None = None


def _get_model_01() -> Model01IgnitionService:
    global _MODEL_01_SERVICE
    if _MODEL_01_SERVICE is None:
        _MODEL_01_SERVICE = Model01IgnitionService()
    return _MODEL_01_SERVICE


@app.get("/api/model01/predict")
def api_model_01_predict() -> dict[str, Any]:
    try:
        wx = SESSION.current_weather()
        is_real = ACTIVE_DATASET in ("nilgiris", "nilgiris_selected")
        return _get_model_01().predict_raster(SESSION.engine.forest, wx, is_real_nilgiris=is_real)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Model 01 inference error: {exc}") from exc


@app.get("/api/model01/evaluation")
def api_model_01_evaluation() -> dict[str, Any]:
    return _get_model_01().evaluation


from backend.predictive.model_02_spread import Model02SpreadService

_MODEL_02_SERVICE: Model02SpreadService | None = None


def _get_model_02() -> Model02SpreadService:
    global _MODEL_02_SERVICE
    if _MODEL_02_SERVICE is None:
        _MODEL_02_SERVICE = Model02SpreadService()
    return _MODEL_02_SERVICE


@app.get("/api/model02/forecast")
def api_model_02_forecast(horizon_min: int = 30, rollouts: int = 6) -> dict[str, Any]:
    try:
        wx = SESSION.current_weather()
        return _get_model_02().forecast(
            SESSION.engine,
            wx,
            horizon_min=max(10, min(int(horizon_min), 240)),
            num_rollouts=max(2, min(int(rollouts), 16)),
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Model 02 forecast error: {exc}") from exc


@app.get("/api/model02/evaluation")
def api_model_02_evaluation() -> dict[str, Any]:
    return _get_model_02().evaluation


from backend.predictive.model_03_behaviour import (
    MODEL_03_EVAL_PATH,
    FireBehaviourPredictor,
    run_model_03_sensitivity_suite,
)

_MODEL_03_PRED = FireBehaviourPredictor()


@app.get("/api/model03/behaviour")
def api_model_03_behaviour() -> dict[str, Any]:
    wx = SESSION.current_weather()
    return _MODEL_03_PRED.evaluate_grid(SESSION.engine.forest, wx)


@app.get("/api/model03/evaluation")
def api_model_03_evaluation() -> dict[str, Any]:
    if not MODEL_03_EVAL_PATH.exists():
        return run_model_03_sensitivity_suite()
    return json.loads(MODEL_03_EVAL_PATH.read_text(encoding="utf-8"))


from backend.predictive.model_04_impact import MODEL_04_EVAL_PATH, FireImpactAssessor

_MODEL_04_ASSESSOR = FireImpactAssessor()


@app.get("/api/model04/impact")
def api_model_04_impact(horizon_steps: int = 12, rollouts: int = 6) -> dict[str, Any]:
    wx = SESSION.current_weather()
    return _MODEL_04_ASSESSOR.assess(
        SESSION.engine,
        wx,
        horizon_steps=max(1, min(int(horizon_steps), 24)),
        num_rollouts=max(2, min(int(rollouts), 16)),
    )


@app.get("/api/model04/evaluation")
def api_model_04_evaluation() -> dict[str, Any]:
    if not MODEL_04_EVAL_PATH.exists():
        return {"status": "not_generated_yet"}
    return json.loads(MODEL_04_EVAL_PATH.read_text(encoding="utf-8"))


from backend.predictive.model_05_optimisation import (
    MODEL_05_EVAL_PATH,
    ResourceOptimiserAI,
    run_model_05_benchmark,
)

_MODEL_05_OPT = ResourceOptimiserAI()


@app.get("/api/model05/recommend")
def api_model_05_recommend(horizon_steps: int = 8) -> dict[str, Any]:
    wx = SESSION.current_weather()
    return _MODEL_05_OPT.recommend_milp(
        SESSION.engine,
        SESSION.units,
        wx,
        horizon_steps=max(1, min(int(horizon_steps), 24)),
    )


@app.get("/api/model05/evaluation")
def api_model_05_evaluation() -> dict[str, Any]:
    if not MODEL_05_EVAL_PATH.exists():
        return run_model_05_benchmark()
    return json.loads(MODEL_05_EVAL_PATH.read_text(encoding="utf-8"))


from backend.predictive.model_06_vegetation import MODEL_06_EVAL_PATH, VegetationFuelPredictor

_MODEL_06_PRED = VegetationFuelPredictor()


@app.get("/api/model06/fuel-condition")
def api_model_06_fuel_condition() -> dict[str, Any]:
    wx = SESSION.current_weather()
    return _MODEL_06_PRED.estimate(SESSION.engine.forest, wx)


@app.get("/api/model06/sentinel2/status")
def api_model_06_sentinel2_status() -> dict[str, Any]:
    from backend.geospatial.sentinel2_sync import get_sentinel2_status

    return get_sentinel2_status()


@app.post("/api/model06/sync-sentinel2")
def api_model_06_sync_sentinel2(lookback_days: int = 45) -> dict[str, Any]:
    from backend.geospatial.sentinel2_sync import sync_sentinel2_bands

    bounds = GEO_EXTRA.get("wgs84_bounds") if isinstance(GEO_EXTRA, dict) else None
    bbox = (
        [
            float(bounds["west_lon"]),
            float(bounds["south_lat"]),
            float(bounds["east_lon"]),
            float(bounds["north_lat"]),
        ]
        if isinstance(bounds, dict) and {"west_lon", "south_lat", "east_lon", "north_lat"}.issubset(bounds.keys())
        else None
    )
    res = sync_sentinel2_bands(bbox=bbox, lookback_days=lookback_days)
    wx = SESSION.current_weather()
    m06 = _MODEL_06_PRED.estimate(SESSION.engine.forest, wx)
    return {**res, "model06_summary": m06.get("summary"), "sentinel2_status": m06.get("sentinel2_status")}


@app.get("/api/model06/evaluation")
def api_model_06_evaluation() -> dict[str, Any]:
    if not MODEL_06_EVAL_PATH.exists():
        return {"status": "not_generated_yet"}
    return json.loads(MODEL_06_EVAL_PATH.read_text(encoding="utf-8"))


from backend.predictive.model_07_smoke import (
    MODEL_07_EVAL_PATH,
    SmokeDispersionPredictor,
    run_model_07_validation,
)

_MODEL_07_PRED = SmokeDispersionPredictor()


@app.get("/api/model07/smoke")
def api_model_07_smoke(horizon_min: int = 30) -> dict[str, Any]:
    wx = SESSION.current_weather()
    return _MODEL_07_PRED.predict(SESSION.engine.forest, wx, horizon_min=max(10, min(int(horizon_min), 180)))


@app.get("/api/model07/evaluation")
def api_model_07_evaluation() -> dict[str, Any]:
    if not MODEL_07_EVAL_PATH.exists():
        return run_model_07_validation()
    return json.loads(MODEL_07_EVAL_PATH.read_text(encoding="utf-8"))


from backend.predictive.model_08_detection import (
    MODEL_08_EVAL_PATH,
    FireDetectionVerifier,
    RawHotspot,
    VerificationStatus,
    run_model_08_validation,
)

_MODEL_08_VERIFIER = FireDetectionVerifier()
_MODEL_08_VERIFIER.load_local_firms_csv()


class HotspotIngestRequest(BaseModel):
    detection_id: str
    source: str = "DEMO_SIMULATION"
    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)
    observed_at: str
    confidence: float = Field(default=0.75, ge=0.0, le=1.0)
    frp_mw: float | None = None
    is_simulation: bool = True
    note: str = ""


class IncidentVerifyRequest(BaseModel):
    status: VerificationStatus


@app.get("/api/model08/incidents")
def api_model_08_incidents() -> dict[str, Any]:
    return _MODEL_08_VERIFIER.snapshot()


@app.post("/api/model08/ingest")
def api_model_08_ingest(req: HotspotIngestRequest) -> dict[str, Any]:
    accepted = _MODEL_08_VERIFIER.ingest(
        RawHotspot(
            detection_id=req.detection_id,
            source=req.source,
            latitude=req.latitude,
            longitude=req.longitude,
            observed_at=req.observed_at,
            confidence=req.confidence,
            frp_mw=req.frp_mw,
            is_simulation=req.is_simulation,
            note=req.note,
        )
    )
    return {"accepted": accepted, **_MODEL_08_VERIFIER.snapshot()}


@app.post("/api/model08/incidents/{incident_id}/verify")
def api_model_08_verify(incident_id: str, req: IncidentVerifyRequest) -> dict[str, Any]:
    if not _MODEL_08_VERIFIER.set_authorised_status(incident_id, req.status):
        raise HTTPException(status_code=404, detail=f"Incident {incident_id} not found")
    return _MODEL_08_VERIFIER.snapshot()


@app.post("/api/model08/sync-firms")
def api_model_08_sync_firms(days: int = 5, sensor: str = "VIIRS_SNPP_NRT") -> dict[str, Any]:
    res = sync_firms_detections(days=days, sensor=sensor)
    if res.get("synced"):
        _MODEL_08_VERIFIER.load_local_firms_csv()
    return {**res, **_MODEL_08_VERIFIER.snapshot()}


@app.get("/api/model08/evaluation")
def api_model_08_evaluation() -> dict[str, Any]:
    if not MODEL_08_EVAL_PATH.exists():
        return run_model_08_validation()
    return json.loads(MODEL_08_EVAL_PATH.read_text(encoding="utf-8"))


from backend.predictive.model_09_evacuation import MODEL_09_EVAL_PATH, EvacuationRouteAssessor

_MODEL_09_ASSESSOR = EvacuationRouteAssessor()


@app.get("/api/model09/routes")
def api_model_09_routes(horizon_steps: int = 12) -> dict[str, Any]:
    wx = SESSION.current_weather()
    return _MODEL_09_ASSESSOR.assess(
        SESSION.engine,
        wx,
        horizon_steps=max(1, min(int(horizon_steps), 24)),
    )


@app.get("/api/model09/evaluation")
def api_model_09_evaluation() -> dict[str, Any]:
    if not MODEL_09_EVAL_PATH.exists():
        return {"status": "not_generated_yet"}
    return json.loads(MODEL_09_EVAL_PATH.read_text(encoding="utf-8"))


from backend.predictive.model_12_recovery import (
    MODEL_12_EVAL_PATH,
    PostFireRecoveryAssessor,
    run_model_12_validation,
)

_MODEL_12_ASSESSOR = PostFireRecoveryAssessor()


@app.get("/api/model12/postfire")
def api_model_12_postfire() -> dict[str, Any]:
    return _MODEL_12_ASSESSOR.assess(SESSION.engine.forest)


@app.get("/api/model12/evaluation")
def api_model_12_evaluation() -> dict[str, Any]:
    if not MODEL_12_EVAL_PATH.exists():
        return run_model_12_validation()
    return json.loads(MODEL_12_EVAL_PATH.read_text(encoding="utf-8"))


from backend.predictive.model_11_xai import (
    MODEL_11_EVAL_PATH,
    ExplainabilityUncertaintyFramework,
    run_model_11_validation,
)

_MODEL_11_FW: ExplainabilityUncertaintyFramework | None = None


def _get_model_11() -> ExplainabilityUncertaintyFramework:
    global _MODEL_11_FW
    if _MODEL_11_FW is None:
        _MODEL_11_FW = ExplainabilityUncertaintyFramework()
    return _MODEL_11_FW


@app.get("/api/model11/explain")
def api_model_11_explain(y: int = 32, x: int = 32) -> dict[str, Any]:
    wx = SESSION.current_weather()
    is_real = ACTIVE_DATASET in ("nilgiris", "nilgiris_selected")
    return _get_model_11().summarize(SESSION.engine, wx, row=y, col=x, is_real_nilgiris=is_real)


@app.get("/api/model11/evaluation")
def api_model_11_evaluation() -> dict[str, Any]:
    if not MODEL_11_EVAL_PATH.exists():
        return run_model_11_validation()
    return json.loads(MODEL_11_EVAL_PATH.read_text(encoding="utf-8"))


from backend.predictive.status_registry import build_models_status_registry
from backend.core.dual_alerts_bridge import (
    dispatch_simulation_to_alert_hub,
    extract_simulation_impact_summary,
    resolve_alert_hub_url,
)


class SimulationNotificationRequest(BaseModel):
    event_type: str = "FIRE_IGNITION"
    location_name: str | None = None
    custom_message: str | None = None
    dispatch_operations: bool = True
    create_community_proposal: bool = True
    is_ml_prediction_only: bool = False
    target_url: str | None = None


@app.get("/api/notifications/status")
def api_notifications_status() -> dict[str, Any]:
    wx = SESSION.current_weather()
    impact = _MODEL_04_ASSESSOR.assess(SESSION.engine, wx, horizon_steps=6)
    summary = extract_simulation_impact_summary(SESSION, GEO_EXTRA, ACTIVE_DATASET, impact_report=impact)
    hub_url = resolve_alert_hub_url()
    hub_health: dict[str, Any] | None = None
    hub_reachable = False
    try:
        with httpx.Client(timeout=3.0) as client:
            resp = client.get(f"{hub_url}/health")
            if resp.status_code == 200:
                hub_health = resp.json()
                hub_reachable = True
    except Exception:
        hub_reachable = False
    public_hub_url = os.environ.get("FIRELINE_ALERT_PUBLIC_URL", "").strip().rstrip("/") or hub_url
    return {
        "hub_url": hub_url,
        "public_hub_url": public_hub_url,
        "hub_reachable": hub_reachable,
        "hub_health": hub_health,
        "simulation_summary": summary,
    }


@app.post("/api/notifications/dispatch-simulation")
def api_dispatch_simulation_incident(req: SimulationNotificationRequest) -> dict[str, Any]:
    wx = SESSION.current_weather()
    impact = _MODEL_04_ASSESSOR.assess(SESSION.engine, wx, horizon_steps=6)
    summary = extract_simulation_impact_summary(SESSION, GEO_EXTRA, ACTIVE_DATASET, impact_report=impact)
    return dispatch_simulation_to_alert_hub(
        summary=summary,
        event_type=req.event_type,
        location_name=req.location_name,
        custom_message=req.custom_message,
        dispatch_operations=req.dispatch_operations,
        create_community_proposal=req.create_community_proposal,
        is_ml_prediction_only=req.is_ml_prediction_only,
        target_url=req.target_url,
    )


@app.api_route("/api/alert-hub/{hub_path:path}", methods=["GET", "POST", "DELETE"])
async def proxy_alert_hub(hub_path: str, request: Request) -> Response:
    """Same-origin bridge to standalone FIRELINE ALERT Dual Notification Backend (default :8010)."""
    hub_url = resolve_alert_hub_url()
    target = f"{hub_url}/{hub_path}"
    if request.url.query:
        target = f"{target}?{request.url.query}"
    fwd_headers = {
        k: v
        for k, v in request.headers.items()
        if k.lower() in {"content-type", "x-api-key", "x-ops-token", "x-approver-token", "x-device-token", "x-operator-id", "x-operator-role"}
    }
    body = await request.body()
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.request(request.method, target, content=body if body else None, headers=fwd_headers)
        return Response(
            content=resp.content,
            status_code=resp.status_code,
            media_type=resp.headers.get("content-type", "application/json"),
        )
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail=f"FIRELINE ALERT backend ({hub_url}) unreachable: {exc}",
        ) from exc


@app.get("/api/realtime/status")
def api_realtime_status() -> dict[str, Any]:
    from backend.geospatial.realtime_sync import get_cached_realtime_status
    from backend.geospatial.sentinel2_sync import get_sentinel2_status

    s2 = get_sentinel2_status()
    return {
        "dataset": ACTIVE_DATASET,
        "firms_key_configured": bool(os.environ.get("NASA_FIRMS_MAP_KEY", "").strip()),
        "cdse_configured": bool(s2.get("cdse_configured")),
        "sentinel2": s2,
        **get_cached_realtime_status(),
    }


@app.post("/api/realtime/sync")
def api_realtime_sync() -> dict[str, Any]:
    from backend.geospatial.realtime_sync import sync_realtime_weather_and_aqi

    lat = float(GEO_EXTRA.get("center_lat", 11.42355)) if GEO_EXTRA else 11.42355
    lon = float(GEO_EXTRA.get("center_lon", 76.684494)) if GEO_EXTRA else 76.684494
    res = sync_realtime_weather_and_aqi(lat=lat, lon=lon, include_firms=True)
    series = res.pop("series", None)
    if series is not None and ACTIVE_DATASET in ("nilgiris", "nilgiris_selected"):
        TIMELINE.base_series = series
        TIMELINE.length = int(len(series["speed"]))
        SESSION.scenario_data = TIMELINE.build_scenario(SESSION.scenario_id)
    if res.get("firms_synced"):
        _MODEL_08_VERIFIER.load_local_firms_csv()
    return {
        "dataset": ACTIVE_DATASET,
        "timeline_updated": bool(series is not None and ACTIVE_DATASET in ("nilgiris", "nilgiris_selected")),
        "current_sim_weather": SESSION.current_weather().to_dict(),
        **res,
    }


@app.get("/api/models/status")
def api_models_status() -> dict[str, Any]:
    return build_models_status_registry(
        model_01_svc=_get_model_01(),
        model_02_svc=_get_model_02(),
        firms_csv_present=bool(_MODEL_08_VERIFIER.snapshot().get("local_firms_csv_present", False)),
    )


# Serve built React frontend in production/offline mode if available
FRONTEND_DIST = ROOT_DIR / "frontend" / "dist"
if FRONTEND_DIST.exists():
    assets_dir = FRONTEND_DIST / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}")
    def serve_spa(full_path: str):
        if full_path == "api" or full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail=f"API endpoint '/{full_path}' not found")
        candidate = (FRONTEND_DIST / full_path).resolve()
        if full_path and candidate.is_file() and str(candidate).startswith(str(FRONTEND_DIST.resolve())):
            return FileResponse(str(candidate))
        return FileResponse(str(FRONTEND_DIST / "index.html"))
