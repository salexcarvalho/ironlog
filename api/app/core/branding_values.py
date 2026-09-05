"""IronLog API — Cor e URL de marca: uma regra só para as três rotas de escrita.

`GymBrandingModel` é escrito por três caminhos:

| Rota                              | quem pode              | validava a URL |
|-----------------------------------|------------------------|----------------|
| `PATCH /management/whitelabel`    | `branding:write` (RBAC)| sim            |
| `POST /whitelabel/config/me`      | qualquer autenticado   | **não**        |
| `POST /management/branding/*`     | `branding:write` (RBAC)| não recebe URL |

A do meio só fazia `.strip()`. O app Flutter valida o esquema na tela, mas
validação de cliente não é validação. Resultado reproduzido: `support_url` com
`javascript:` e `logo_url` com `data:text/html;base64,...` entravam no banco e
saíam por `GET /whitelabel/config/{gym_slug}`, que é **público e sem
autenticação** — o endpoint que o app usa para carregar a marca pelo slug.
`support_url` vira `href` de link na interface.

O regex de cor hexadecimal estava declarado três vezes, em três routers (um
deles nem usava). Está aqui uma vez.
"""

from __future__ import annotations

import re
from urllib.parse import urlparse

from fastapi import HTTPException, status

#: `#RRGGBB`. Era declarado em `management.py`, `whitelabel.py` e `branding.py`.
HEX_COLOR_REGEX = re.compile(r"^#[0-9A-Fa-f]{6}$")

#: Esquemas aceitos em qualquer URL de marca. `javascript:` e `data:` ficam de
#: fora porque a URL é renderizada como link e como imagem no app e no
#: dashboard.
ALLOWED_URL_SCHEMES = frozenset({"http", "https"})


def normalize_hex_color(value: str | None, *, field_name: str) -> str | None:
    """Valida `#RRGGBB` e devolve em maiúsculas. `None` passa direto."""
    if value is None:
        return None
    normalized = value.strip().upper()
    if not HEX_COLOR_REGEX.fullmatch(normalized):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"Invalid {field_name}. Use #RRGGBB.",
        )
    return normalized


def normalize_http_url(value: str | None, *, field_name: str) -> str | None:
    """Exige http/https com host. String vazia vira `None`."""
    if value is None:
        return None
    normalized = value.strip()
    if not normalized:
        return None
    parsed = urlparse(normalized)
    if parsed.scheme.lower() not in ALLOWED_URL_SCHEMES or not parsed.netloc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"Invalid {field_name}. Use http/https URL.",
        )
    return normalized
