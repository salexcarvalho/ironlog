#!/usr/bin/env python3
"""Simple metrics threshold checker for operational alerting."""

from __future__ import annotations

import os
import sys

import httpx


def env_float(name: str, default: float) -> float:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    return float(raw)


def env_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    return int(raw)


def main() -> None:
    base_url = os.getenv("METRICS_BASE_URL", "").rstrip("/")
    if not base_url:
        raise RuntimeError("Missing METRICS_BASE_URL")

    threshold_p95 = env_float("ALERT_P95_SECONDS", 2.0)
    threshold_5xx = env_int("ALERT_5XX_COUNT", 1)
    threshold_csrf = env_int("ALERT_CSRF_403_COUNT", 20)

    with httpx.Client(timeout=15.0) as client:
        response = client.get(f"{base_url}/api/v1/health/metrics")
        response.raise_for_status()
        payload = response.json()
        data = payload.get("data", payload)
        metrics = data.get("metrics", {})

    p95 = float(metrics.get("latency", {}).get("p95_seconds", 0.0))
    errors = metrics.get("errors", {})
    count_5xx = int(errors.get("server_5xx", 0))
    count_csrf = int(errors.get("csrf_denied_403", 0))

    failures = []
    if p95 > threshold_p95:
        failures.append(f"p95_seconds={p95} > {threshold_p95}")
    if count_5xx >= threshold_5xx:
        failures.append(f"server_5xx={count_5xx} >= {threshold_5xx}")
    if count_csrf >= threshold_csrf:
        failures.append(f"csrf_denied_403={count_csrf} >= {threshold_csrf}")

    if failures:
        print("[ALERT] " + "; ".join(failures))
        sys.exit(1)

    print(
        "[OK]",
        f"p95={p95}",
        f"server_5xx={count_5xx}",
        f"csrf_denied_403={count_csrf}",
    )


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # noqa: BLE001
        print(f"[ERROR] {exc}")
        sys.exit(1)

