#!/usr/bin/env python3
"""Semeia o cenário que o E2E do dashboard espera.

O E2E precisa de um owner com **duas** academias: o teste de troca de tenant
verifica que o header `X-Gym-Id` da chamada seguinte muda, e para isso o
seletor precisa de mais de uma opção.

Fala com a API por HTTP em vez de escrever no banco direto — assim o script
também serve de verificação de que a API subiu e responde, que é o que o E2E
vai precisar em seguida.

Idempotente: reexecutar não duplica nada nem falha.

Uso:
    python scripts/seed_e2e_scenario.py
    python scripts/seed_e2e_scenario.py --base-url http://127.0.0.1:9500
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

DEFAULT_BASE_URL = "http://127.0.0.1:9500"

# Credenciais de um usuário descartável, criado num banco de teste. Não são
# segredo — o E2E precisa saber com quem loga —, mas ficam sobrescrevíveis por
# ambiente para que o CI possa usar outras sem editar o script. Os mesmos nomes
# são lidos por `tests/e2e/auth.setup.ts`.
EMAIL = os.getenv("E2E_EMAIL", "e2e-owner@example.com")
PASSWORD = os.getenv("E2E_PASSWORD", "securePassword123!")
GYMS = [("Academia Alpha", "alpha-e2e"), ("Academia Beta", "beta-e2e")]


def request(
    method: str,
    url: str,
    *,
    body: dict | None = None,
    token: str | None = None,
) -> tuple[int, dict]:
    data = json.dumps(body).encode() if body is not None else None
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as response:  # noqa: S310 - URL local
            return response.status, json.loads(response.read() or b"{}")
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        try:
            return exc.code, json.loads(raw or b"{}")
        except json.JSONDecodeError:
            return exc.code, {"raw": raw.decode(errors="replace")}


def wait_for_api(base_url: str, attempts: int = 60) -> None:
    for attempt in range(attempts):
        try:
            status, _ = request("GET", f"{base_url}/api/v1/health")
            if status == 200:
                print(f"API respondendo em {base_url}")
                return
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            pass
        time.sleep(1)
        if attempt and attempt % 10 == 0:
            print(f"  aguardando a API… ({attempt}s)")
    raise SystemExit(f"A API não respondeu em {base_url} dentro do tempo limite.")


def obtain_token(base_url: str) -> str:
    """Registra o owner, ou loga se ele já existir."""
    status, payload = request(
        "POST",
        f"{base_url}/api/v1/auth/register",
        body={"name": "E2E Owner", "email": EMAIL, "password": PASSWORD},
    )
    if status in (200, 201):
        print(f"owner criado: {EMAIL}")
    else:
        status, payload = request(
            "POST",
            f"{base_url}/api/v1/auth/login",
            body={"email": EMAIL, "password": PASSWORD},
        )
        if status != 200:
            raise SystemExit(f"Não foi possível autenticar o owner: {status} {payload}")
        print(f"owner já existia, autenticado: {EMAIL}")

    return payload["data"]["tokens"]["access_token"]


def ensure_gyms(base_url: str, token: str) -> list[str]:
    status, payload = request("GET", f"{base_url}/api/v1/management/gyms", token=token)
    if status != 200:
        raise SystemExit(f"Falha ao listar academias: {status} {payload}")
    existentes = {gym["slug"]: gym["id"] for gym in payload["data"]["gyms"]}

    ids = []
    for name, slug in GYMS:
        if slug in existentes:
            print(f"academia já existia: {slug}")
            ids.append(existentes[slug])
            continue

        encoded = urllib.parse.urlencode({"name": name, "slug": slug})
        status, payload = request("POST", f"{base_url}/api/v1/management/gyms?{encoded}", token=token)
        if status not in (200, 201):
            raise SystemExit(f"Falha ao criar {slug}: {status} {payload}")
        ids.append(payload["data"]["id"])
        print(f"academia criada: {slug}")

    return ids


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    args = parser.parse_args()

    base_url = args.base_url.rstrip("/")
    wait_for_api(base_url)
    token = obtain_token(base_url)
    ids = ensure_gyms(base_url, token)

    if len(ids) < 2:
        print("O E2E precisa de duas academias para testar a troca de tenant.", file=sys.stderr)
        return 1

    print(f"\ncenário pronto: {len(ids)} academias para {EMAIL}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
