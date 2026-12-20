"""Authentication, role enforcement, credential hygiene, and safety gates for FIRELINE ALERT."""
from __future__ import annotations

import hmac
import os
from typing import Iterable

from fastapi import Header, HTTPException, status

APPROVER_ROLES = {"INCIDENT_MANAGER", "AUTHORISED_DUTY_OFFICER"}
OPERATIONS_ROLES = {
    "CONTROL_ROOM_OPERATOR",
    "INCIDENT_MANAGER",
    "RESPONSE_TEAM",
    "DEMO_FIRE_UNIT",
    "AUTHORISED_DUTY_OFFICER",
}


def public_warning_broadcast_enabled() -> bool:
    """Real government/public broadcast stays OFF unless explicitly configured by an authorised authority."""
    flag = os.environ.get("FIRELINE_PUBLIC_WARNING_AUTHORISED", "").strip().lower()
    authority_token = os.environ.get("FIRELINE_PUBLIC_AUTHORITY_TOKEN", "").strip()
    return flag in {"1", "true", "yes"} and bool(authority_token)


def auth_is_enabled() -> bool:
    return bool(
        os.environ.get("FIRELINE_ALERT_API_KEY", "").strip()
        or os.environ.get("FIRELINE_OPERATIONS_TOKEN", "").strip()
        or os.environ.get("FIRELINE_APPROVER_TOKEN", "").strip()
    )


def _check_token(provided: str | None, env_names: Iterable[str]) -> bool:
    if not provided:
        return False
    for name in env_names:
        expected = os.environ.get(name, "").strip()
        if expected and hmac.compare_digest(provided, expected):
            return True
    return False


def verify_api_key(x_api_key: str | None = Header(default=None)) -> None:
    """Legacy Model 10 X-API-Key guard when FIRELINE_ALERT_API_KEY is configured."""
    expected = os.environ.get("FIRELINE_ALERT_API_KEY", "").strip()
    if not expected:
        return
    if not x_api_key or not hmac.compare_digest(x_api_key, expected):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or missing X-API-Key")


def verify_operations_access(
    x_api_key: str | None = Header(default=None),
    x_ops_token: str | None = Header(default=None),
    x_operator_role: str | None = Header(default=None),
) -> str:
    """Validate operational user credentials when server auth env vars are enabled."""
    ops_secret = os.environ.get("FIRELINE_OPERATIONS_TOKEN", "").strip()
    api_secret = os.environ.get("FIRELINE_ALERT_API_KEY", "").strip()
    if ops_secret or api_secret:
        token = x_ops_token or x_api_key
        if not _check_token(token, ("FIRELINE_OPERATIONS_TOKEN", "FIRELINE_ALERT_API_KEY", "FIRELINE_APPROVER_TOKEN")):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Operational authentication required (X-Ops-Token or X-API-Key).",
            )
    role = (x_operator_role or "CONTROL_ROOM_OPERATOR").strip().upper()
    if role not in OPERATIONS_ROLES:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=f"Unsupported operations role: {role}")
    return role


def verify_approver_access(
    approver_role: str,
    x_api_key: str | None = None,
    x_approver_token: str | None = None,
) -> str:
    """Enforce human authorisation role and token (if configured) before approving a community warning."""
    role = approver_role.strip().upper()
    if role not in APPROVER_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Role '{role}' is not authorised to approve community warnings. Allowed: {sorted(APPROVER_ROLES)}.",
        )
    approver_secret = os.environ.get("FIRELINE_APPROVER_TOKEN", "").strip()
    api_secret = os.environ.get("FIRELINE_ALERT_API_KEY", "").strip()
    if approver_secret or api_secret:
        token = x_approver_token or x_api_key
        if not _check_token(token, ("FIRELINE_APPROVER_TOKEN", "FIRELINE_ALERT_API_KEY")):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authorised approver token required (X-Approver-Token or X-API-Key).",
            )
    return role


def verify_device_registration_access(
    x_api_key: str | None = Header(default=None),
    x_device_token: str | None = Header(default=None),
) -> None:
    """Protect device registration when FIRELINE_DEVICE_REG_TOKEN or FIRELINE_ALERT_API_KEY is configured."""
    reg_secret = os.environ.get("FIRELINE_DEVICE_REG_TOKEN", "").strip()
    api_secret = os.environ.get("FIRELINE_ALERT_API_KEY", "").strip()
    if not (reg_secret or api_secret):
        return
    token = x_device_token or x_api_key
    if not _check_token(token, ("FIRELINE_DEVICE_REG_TOKEN", "FIRELINE_ALERT_API_KEY")):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Device registration token required (X-Device-Token or X-API-Key).",
        )


def mask_token(token: str | None) -> str:
    if not token:
        return "ws-only"
    clean = token.strip()
    if len(clean) <= 10:
        return "***"
    return f"{clean[:4]}...{clean[-4:]}"
