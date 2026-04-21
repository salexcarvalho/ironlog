#!/usr/bin/env python3
"""Staging smoke gate for dashboard critical flow.

Flow validated:
1) login
2) tenant switch/list gyms
3) management operation (overview)
4) logout

Required env vars:
- STAGING_API_BASE_URL (example: https://api-staging.ironlog.app/api/v1)
- STAGING_EMAIL
- STAGING_PASSWORD

Optional:
- STAGING_GYM_ID
- STAGING_CSRF_HEADER (default: X-CSRF-Token)
- STAGING_CSRF_COOKIE (default: ironlog_csrf_token)
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass

import httpx


@dataclass
class StagingConfig:
    base_url: str
    email: str
    password: str
    gym_id: str | None
    csrf_header: str
    csrf_cookie: str


def _require_env(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(f"Missing required env var: {name}")
    return value


def _response_data(res: httpx.Response) -> dict:
    payload = res.json()
    if isinstance(payload, dict) and "data" in payload:
        return payload["data"] or {}
    return payload if isinstance(payload, dict) else {}


def load_config() -> StagingConfig:
    return StagingConfig(
        base_url=_require_env("STAGING_API_BASE_URL").rstrip("/"),
        email=_require_env("STAGING_EMAIL"),
        password=_require_env("STAGING_PASSWORD"),
        gym_id=os.getenv("STAGING_GYM_ID"),
        csrf_header=os.getenv("STAGING_CSRF_HEADER", "X-CSRF-Token"),
        csrf_cookie=os.getenv("STAGING_CSRF_COOKIE", "ironlog_csrf_token"),
    )


def fail(step: str, message: str) -> None:
    print(f"[FAIL] {step}: {message}")
    raise RuntimeError(message)


def main() -> None:
    cfg = load_config()
    print("[INFO] running staging smoke gate")
    print(f"[INFO] base_url={cfg.base_url}")

    with httpx.Client(base_url=cfg.base_url, timeout=20.0, follow_redirects=True) as client:
        # 1) login
        login = client.post(
            "/auth/login",
            json={"email": cfg.email, "password": cfg.password},
        )
        if login.status_code != 200:
            fail("login", f"unexpected status={login.status_code} body={login.text[:400]}")
        print("[PASS] login")

        csrf_token = client.cookies.get(cfg.csrf_cookie)
        if not csrf_token:
            fail("csrf_cookie", f"cookie '{cfg.csrf_cookie}' not found after login")

        headers = {cfg.csrf_header: csrf_token}

        # 2) list gyms / select tenant
        gyms_res = client.get("/management/gyms")
        if gyms_res.status_code != 200:
            fail("list_gyms", f"unexpected status={gyms_res.status_code} body={gyms_res.text[:400]}")
        gyms_data = _response_data(gyms_res).get("gyms", [])
        if not gyms_data:
            fail("list_gyms", "no gyms returned for staging user")
        gym_id = cfg.gym_id or gyms_data[0]["id"]
        headers["X-Gym-Id"] = gym_id
        print(f"[PASS] tenant selected gym_id={gym_id}")

        # 3) management operation
        overview = client.get("/management/overview", headers=headers)
        if overview.status_code != 200:
            fail("overview", f"unexpected status={overview.status_code} body={overview.text[:400]}")
        print("[PASS] overview")

        # 4) logout
        logout = client.post("/auth/logout", headers=headers)
        if logout.status_code not in (200, 204):
            fail("logout", f"unexpected status={logout.status_code} body={logout.text[:400]}")
        print("[PASS] logout")

    print("[PASS] staging smoke gate completed")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # noqa: BLE001
        print(f"[ERROR] {exc}")
        sys.exit(1)

