from __future__ import annotations

from unittest.mock import MagicMock, patch

import numpy as np
from rasterio.io import MemoryFile
from rasterio.transform import from_origin

from backend.geospatial import sentinel2_sync


def test_sentinel2_sync_without_credentials(monkeypatch) -> None:
    monkeypatch.delenv("CDSE_CLIENT_ID", raising=False)
    monkeypatch.delenv("CDSE_CLIENT_SECRET", raising=False)
    res = sentinel2_sync.sync_sentinel2_bands()
    assert res["synced"] is False
    assert res["cdse_configured"] is False
    assert "CDSE_CLIENT_ID" in res["error"]


def test_sentinel2_sync_with_mock_cdse_geotiff(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("CDSE_CLIENT_ID", "demo-id")
    monkeypatch.setenv("CDSE_CLIENT_SECRET", "demo-secret")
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
        ds.write(np.full((64, 64), 0.08, dtype=np.float32), 1)  # B04 Red
        ds.write(np.full((64, 64), 0.42, dtype=np.float32), 2)  # B08 NIR
        ds.write(np.full((64, 64), 0.22, dtype=np.float32), 3)  # B11 SWIR
        ds.write(np.full((64, 64), 4.0, dtype=np.float32), 4)   # SCL class 4 (vegetation)
    tif_bytes = mem.read()
    mem.close()

    tok_resp = MagicMock(status_code=200)
    tok_resp.json.return_value = {"access_token": "tok-123"}
    proc_resp = MagicMock(status_code=200, content=tif_bytes)

    client_ctx = MagicMock()
    client_ctx.__enter__.return_value.post.side_effect = [tok_resp, proc_resp]

    with patch.object(sentinel2_sync.httpx, "Client", return_value=client_ctx):
        res = sentinel2_sync.sync_sentinel2_bands()

    assert res["synced"] is True
    assert res["cdse_configured"] is True
    assert (tmp_path / "sentinel2_bands.npz").exists()
    assert res["cloud_masked_pct"] == 0.0
    assert 0.65 <= res["mean_ndvi"] <= 0.70
    assert 0.25 <= res["mean_ndmi"] <= 0.35
