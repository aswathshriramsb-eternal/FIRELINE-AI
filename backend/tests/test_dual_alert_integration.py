"""Integration tests connecting FIRELINE AI simulation state (8005) to Dual Notification Hub (8010)."""
from __future__ import annotations

import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

from backend.api.main import app


def test_simulation_to_dual_notification_bridge(tmp_path: Path, monkeypatch) -> None:
    # Point FIRELINE-ALERT backend at an isolated temp SQLite DB and run it in-process via httpx ASGITransport
    alert_backend_root = Path(__file__).resolve().parents[2] / "FIRELINE-ALERT" / "backend"
    if str(alert_backend_root) not in sys.path:
        sys.path.insert(0, str(alert_backend_root))
    os.environ["FIRELINE_ALERT_DB"] = str(tmp_path / "bridge_alerts.db")
    from app.main import app as alert_app  # type: ignore  # noqa: WPS433

    import httpx
    import backend.core.dual_alerts_bridge as bridge

    class _SyncAsgiClient:
        def __init__(self, *args, **kwargs) -> None:
            self._tc = TestClient(alert_app)

        def __enter__(self):
            self._tc.__enter__()
            return self

        def __exit__(self, *exc):
            return self._tc.__exit__(*exc)

        def post(self, url: str, json=None, headers=None):
            path = "/" + url.split("://", 1)[1].split("/", 1)[1]
            return self._tc.post(path, json=json, headers=headers)

        def get(self, url: str, headers=None):
            path = "/" + url.split("://", 1)[1].split("/", 1)[1]
            return self._tc.get(path, headers=headers)

    monkeypatch.setattr(bridge.httpx, "Client", _SyncAsgiClient)

    with TestClient(app) as main_client:
        main_client.post("/api/step", json={"steps": 3})
        resp = main_client.post(
            "/api/notifications/dispatch-simulation",
            json={
                "event_type": "FIRE_IGNITION",
                "dispatch_operations": True,
                "create_community_proposal": True,
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["errors"] == []
        assert data["incident_created"] is True
        assert data["operations_alert"]["channel"] == "OPERATIONS"
        assert data["community_proposal"]["state"] == "PROPOSED"
        assert data["community_proposal"]["approved_by"] is None
        assert "[DEMO / SIMULATION]" in data["community_proposal"]["title_en"]

    os.environ.pop("FIRELINE_ALERT_DB", None)


def test_env_loader_respects_host_overrides_and_gitignore(tmp_path: Path, monkeypatch) -> None:
    from backend.core.config import ROOT_DIR, load_env_file

    env_file = tmp_path / ".env"
    env_file.write_text(
        '# comment\nNASA_FIRMS_MAP_KEY="from-dotenv-file"\nTEST_DEPLOY_OVERRIDE=from-dotenv\n',
        encoding="utf-8",
    )
    monkeypatch.delenv("NASA_FIRMS_MAP_KEY", raising=False)
    monkeypatch.setenv("TEST_DEPLOY_OVERRIDE", "from-cloud-host")

    load_env_file(env_file)

    assert os.environ["NASA_FIRMS_MAP_KEY"] == "from-dotenv-file"
    assert os.environ["TEST_DEPLOY_OVERRIDE"] == "from-cloud-host"

    gitignore_txt = (ROOT_DIR / ".gitignore").read_text(encoding="utf-8")
    assert ".env" in gitignore_txt
    assert "!.env.example" in gitignore_txt
    assert "google-services.json" in gitignore_txt
    assert (ROOT_DIR / ".env.example").is_file()
