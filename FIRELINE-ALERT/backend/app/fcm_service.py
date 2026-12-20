"""Zero-cost Firebase Cloud Messaging (FCM HTTP v1) client using server-side env credentials only.

Credentials are read strictly from server environment variables:
- FIREBASE_SERVICE_ACCOUNT_JSON (file path OR raw JSON service account string)
- GOOGLE_APPLICATION_CREDENTIALS (standard GCP service account file path fallback)

Never exposes credentials to frontend code. When credentials are absent, reports
FCM_NOT_CONFIGURED honestly rather than fabricating live Firebase deliveries.
"""
from __future__ import annotations

import base64
import json
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding

FCM_SCOPE = "https://www.googleapis.com/auth/firebase.messaging"
OAUTH_TOKEN_URL = "https://oauth2.googleapis.com/token"


@dataclass
class FcmDeliveryResult:
    sent: bool
    retryable: bool
    status: str  # SENT | QUEUED_RETRY | FAILED_PERMANENT | NOT_CONFIGURED
    detail: str
    message_name: str | None = None


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _load_service_account() -> dict[str, Any] | None:
    raw = (
        os.environ.get("FIREBASE_SERVICE_ACCOUNT_JSON", "").strip()
        or os.environ.get("GOOGLE_APPLICATION_CREDENTIALS", "").strip()
    )
    if not raw:
        return None
    if raw.startswith("{"):
        data = json.loads(raw)
    else:
        p = Path(raw)
        if not p.exists():
            return None
        data = json.loads(p.read_text(encoding="utf-8"))
    if not data.get("project_id") or not data.get("client_email") or not data.get("private_key"):
        return None
    return data


def is_fcm_configured() -> bool:
    try:
        return _load_service_account() is not None
    except Exception:
        return False


class FcmClient:
    """Minimal, zero-dependency (cryptography + httpx) FCM HTTP v1 sender."""

    def __init__(self) -> None:
        self._cached_token: str | None = None
        self._cached_exp: float = 0.0

    def _mint_access_token(self, sa: dict[str, Any]) -> str:
        now = int(time.time())
        if self._cached_token and now < self._cached_exp - 60:
            return self._cached_token

        header = _b64url(json.dumps({"alg": "RS256", "typ": "JWT"}, separators=(",", ":")).encode("utf-8"))
        claims = _b64url(
            json.dumps(
                {
                    "iss": sa["client_email"],
                    "scope": FCM_SCOPE,
                    "aud": OAUTH_TOKEN_URL,
                    "iat": now,
                    "exp": now + 3600,
                },
                separators=(",", ":"),
            ).encode("utf-8")
        )
        signing_input = f"{header}.{claims}".encode("ascii")
        private_key = serialization.load_pem_private_key(sa["private_key"].encode("utf-8"), password=None)
        sig = private_key.sign(signing_input, padding.PKCS1v15(), hashes.SHA256())
        assertion = f"{header}.{claims}.{_b64url(sig)}"

        with httpx.Client(timeout=10.0) as client:
            resp = client.post(
                OAUTH_TOKEN_URL,
                data={
                    "grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
                    "assertion": assertion,
                },
            )
            resp.raise_for_status()
            token_data = resp.json()
        self._cached_token = str(token_data["access_token"])
        self._cached_exp = now + float(token_data.get("expires_in", 3600))
        return self._cached_token

    def send_to_token(
        self,
        fcm_token: str,
        title: str,
        body: str,
        data: dict[str, str],
        android_channel_id: str,
        high_priority: bool = True,
    ) -> FcmDeliveryResult:
        if not fcm_token or not fcm_token.strip():
            return FcmDeliveryResult(False, False, "FAILED_PERMANENT", "Empty device FCM token.")
        try:
            sa = _load_service_account()
        except Exception as exc:
            return FcmDeliveryResult(False, False, "NOT_CONFIGURED", f"Invalid FCM service account config: {exc}")

        if sa is None:
            return FcmDeliveryResult(
                sent=False,
                retryable=False,
                status="NOT_CONFIGURED",
                detail="Server FCM credentials not configured (FIREBASE_SERVICE_ACCOUNT_JSON unset); local WebSocket/Room fallback active.",
            )

        endpoint = f"https://fcm.googleapis.com/v1/projects/{sa['project_id']}/messages:send"
        message_payload = {
            "message": {
                "token": fcm_token.strip(),
                "notification": {"title": title[:180], "body": body[:500]},
                "data": {k: str(v)[:1000] for k, v in data.items()},
                "android": {
                    "priority": "HIGH" if high_priority else "NORMAL",
                    "notification": {
                        "channel_id": android_channel_id,
                        "sound": "default" if high_priority else None,
                    },
                },
            }
        }
        # Strip None values cleanly
        if message_payload["message"]["android"]["notification"]["sound"] is None:
            del message_payload["message"]["android"]["notification"]["sound"]

        try:
            access_token = self._mint_access_token(sa)
            with httpx.Client(timeout=10.0) as client:
                resp = client.post(
                    endpoint,
                    headers={"Authorization": f"Bearer {access_token}", "Content-Type": "application/json"},
                    json=message_payload,
                )
            if 200 <= resp.status_code < 300:
                body_json = resp.json()
                return FcmDeliveryResult(
                    sent=True,
                    retryable=False,
                    status="SENT",
                    detail="Delivered via FCM HTTP v1.",
                    message_name=body_json.get("name"),
                )
            if resp.status_code in (400, 404):
                return FcmDeliveryResult(False, False, "FAILED_PERMANENT", f"FCM rejected token ({resp.status_code}): {resp.text[:240]}")
            return FcmDeliveryResult(False, True, "QUEUED_RETRY", f"FCM transient HTTP {resp.status_code}: {resp.text[:240]}")
        except httpx.RequestError as exc:
            return FcmDeliveryResult(False, True, "QUEUED_RETRY", f"Network error calling FCM: {exc}")
        except Exception as exc:
            return FcmDeliveryResult(False, True, "QUEUED_RETRY", f"FCM dispatch error: {exc}")


fcm_client = FcmClient()
