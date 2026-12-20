from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import numpy as np
from fastapi.testclient import TestClient
from rasterio.io import MemoryFile
from rasterio.transform import from_origin

from backend.api.main import _parse_cors_origins
from backend.geospatial import sentinel2_sync


def test_parse_cors_origins(monkeypatch) -> None:
    monkeypatch.setenv("CORS_ORIGINS", "https://fireline.vercel.app/, http://localhost:5173 ")
    assert _parse_cors_origins() == ["https://fireline.vercel.app", "http://localhost:5173"]
    monkeypatch.delenv("CORS_ORIGINS", raising=False)
    assert _parse_cors_origins() == ["*"]


def test_cdse_token_caching_reuses_token(monkeypatch, tmp_path) -> None:
    sentinel2_sync._clear_token_cache()
    monkeypatch.setenv("CDSE_CLIENT_ID", "cid-cache-test")
    monkeypatch.setenv("CDSE_CLIENT_SECRET", "sec-cache-test")
    monkeypatch.setattr(sentinel2_sync, "NILGIRIS_RAW_DIR", tmp_path)
    monkeypatch.setattr(sentinel2_sync, "SENTINEL2_NPZ_PATH", tmp_path / "sentinel2_bands.npz")
    monkeypatch.setattr(sentinel2_sync, "SENTINEL2_STATUS_PATH", tmp_path / "sentinel2_status.json")

    mem = MemoryFile()
    with mem.open(
        driver="GTiff",
        height=64,
        width=64,
        count=4,
        dtype="float32",
        crs="EPSG:4326",
        transform=from_origin(76.71, 11.41, 0.001, 0.001),
    ) as ds:
        ds.write(np.full((64, 64), 0.1, dtype=np.float32), 1)
        ds.write(np.full((64, 64), 0.4, dtype=np.float32), 2)
        ds.write(np.full((64, 64), 0.2, dtype=np.float32), 3)
        ds.write(np.full((64, 64), 4.0, dtype=np.float32), 4)
    tif_bytes = mem.read()
    mem.close()

    tok_resp = MagicMock(status_code=200)
    tok_resp.json.return_value = {"access_token": "cached-tok", "expires_in": 600}
    proc_resp = MagicMock(status_code=200, content=tif_bytes)

    ctx = MagicMock()
    # First sync calls token + process; second sync reuses cached token -> only process!
    ctx.__enter__.return_value.post.side_effect = [tok_resp, proc_resp, proc_resp]

    with patch.object(sentinel2_sync.httpx, "Client", return_value=ctx):
        r1 = sentinel2_sync.sync_sentinel2_bands()
        r2 = sentinel2_sync.sync_sentinel2_bands()

    assert r1["synced"] is True
    assert r2["synced"] is True
    assert r2["token_cached"] is True
    assert ctx.__enter__.return_value.post.call_count == 3


def test_alert_db_snapshot_export_and_restore(monkeypatch, tmp_path) -> None:
    alert_backend_dir = str(Path(__file__).resolve().parents[2] / "FIRELINE-ALERT" / "backend")
    if alert_backend_dir not in sys.path:
        sys.path.insert(0, alert_backend_dir)

    db1 = tmp_path / "alerts_one.db"
    db2 = tmp_path / "alerts_two.db"
    monkeypatch.setenv("FIRELINE_ALERT_DB", str(db1))

    from app.database import export_db_snapshot, import_db_snapshot, init_db
    from app.main import app as alert_app

    init_db(db1)
    client = TestClient(alert_app)
    res = client.post(
        "/api/demo/trigger-alert",
        json={
            "severity": "HIGH",
            "location_name": "Ketti Valley Sector 4",
            "latitude": 11.375,
            "longitude": 76.735,
            "message": "[DEMO / SIMULATION] Backup/restore verification",
        },
    )
    assert res.status_code == 201

    inc_res = client.post(
        "/api/incidents",
        json={
            "incident_id": "INC-BACKUP-001",
            "event_type": "FIRE_IGNITION",
            "source": "FIRELINE_AI_SIM",
            "simulation_mode": True,
            "severity": "HIGH",
            "location_name": "Ketti Valley Sector 4",
            "latitude": 11.375,
            "longitude": 76.735,
            "impact_radius_km": 2.0,
            "affected_zone": "Ketti Sector",
            "summary": "[DEMO / SIMULATION] Backup verification incident",
        },
    )
    assert inc_res.status_code == 201

    snap_resp = client.get("/api/admin/backup")
    assert snap_resp.status_code == 200
    snap = snap_resp.json()
    assert snap["counts"]["alerts"] >= 1
    assert snap["counts"]["incidents"] >= 1

    restored = import_db_snapshot(snap, db_path=db2)
    assert restored["alerts"] >= 1
    assert restored["incidents"] >= 1
    snap2 = export_db_snapshot(db_path=db2)
    assert snap2["counts"]["alerts"] == snap["counts"]["alerts"]
    assert snap2["counts"]["incidents"] == snap["counts"]["incidents"]
