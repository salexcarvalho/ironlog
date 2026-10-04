"""IronLog API — Validação comum de arquivo enviado.

Havia seis rotas de upload de imagem no projeto e cinco decisões diferentes
sobre o mesmo problema:

| Rota                              | tipo | fallback por extensão | tamanho |
|-----------------------------------|------|-----------------------|---------|
| `branding` (8 endpoints)          | sim  | sim                   | sim     |
| `users` `/me/avatar`              | sim  | sim                   | sim     |
| `management` `/whitelabel/logo`   | sim  | **não**               | sim     |
| `management` `/uploads/exercise-image` | sim | **não**            | sim     |
| `social` `/workouts/{id}/share`   | **não** | —                  | **não** |
| `management` `/workout-templates/{id}/illustration` | sim | **não** | sim |

As três sem fallback recusavam imagem legítima enviada com
`application/octet-stream`, que é o que navegador e cliente HTTP mandam com
frequência. A do social aceitava qualquer arquivo, de qualquer tamanho.

A sexta rota só apareceu depois, ao ranquear handlers por linha que nenhum
teste executa: 63% dela nunca rodava. Concentrar a regra aqui é o que impede a
sétima de inventar a sexta versão.
"""

from pathlib import Path

from fastapi import HTTPException, UploadFile, status

#: Tipos de imagem aceitos nas rotas comuns. SVG fica de fora por padrão:
#: é executável no navegador e só faz sentido onde o autor é a academia.
IMAGE_TYPES: set[str] = {"image/jpeg", "image/png", "image/webp"}

#: Limite padrão. As rotas podem apertar, não afrouxar sem dizer por quê.
MAX_IMAGE_BYTES: int = 5 * 1024 * 1024

_TYPE_BY_EXTENSION = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".svg": "image/svg+xml",
    ".svgz": "image/svg+xml",
}


def resolve_content_type(file: UploadFile, allowed_types: set[str]) -> str | None:
    """Devolve o tipo aceito do arquivo, ou None se nenhum casar.

    O cabeçalho vale primeiro; se ele não estiver na lista, a extensão decide.
    Navegador e cliente HTTP mandam `application/octet-stream` o tempo todo, e
    recusar um PNG legítimo por causa disso mostra "tipo inválido" para um
    arquivo que é válido.
    """
    if file.content_type in allowed_types:
        return file.content_type

    extensao = Path(file.filename or "").suffix.lower()
    tipo = _TYPE_BY_EXTENSION.get(extensao)
    return tipo if tipo in allowed_types else None


async def read_validated_image(
    file: UploadFile,
    *,
    allowed_types: set[str] | None = None,
    max_size: int = MAX_IMAGE_BYTES,
) -> tuple[bytes, str]:
    """Valida tipo e tamanho e devolve `(bytes, content_type resolvido)`.

    Levanta 400 para tipo não permitido e 413 para arquivo grande demais.
    """
    permitidos = allowed_types or IMAGE_TYPES

    tipo = resolve_content_type(file, permitidos)
    if tipo is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Tipo de arquivo inválido. Permitidos: {', '.join(sorted(permitidos))}",
        )

    data = await file.read()
    if len(data) > max_size:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=f"Arquivo muito grande. Máximo: {max_size / (1024 * 1024):.0f} MB",
        )
    return data, tipo
