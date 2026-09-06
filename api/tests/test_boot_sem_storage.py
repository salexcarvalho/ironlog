"""A subida da API não pode depender do object storage estar no ar.

O seed de imagens roda dentro do `lifespan`, antes de o uvicorn aceitar a
primeira conexão. Cada `put_object` contra endpoint inacessível esgota os
retries do urllib3 antes de levantar erro, e são 46 arquivos: no CI a API
demorava mais de um minuto para responder e o passo seguinte desistia. Em
produção é pior — o health check falha e o rollout nunca fecha.

Marcador `smoke`: é sobre a app subir.
"""

import importlib.util
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

from scripts.seed_exercises_images import seed_images

pytestmark = pytest.mark.smoke

RAIZ = Path(__file__).resolve().parents[1]


def _storage_real():
    """Carrega `app/services/storage.py` do disco, sob outro nome.

    O conftest substitui `app.services.storage` por um módulo falso antes de
    qualquer import da app, então nenhum teste da suíte executa o código real de
    storage — foi por isso que este defeito atravessou a suíte inteira. Carregar
    o arquivo direto permite exercitá-lo sem desmontar o stub que o resto dos
    testes usa.
    """
    caminho = RAIZ / "app" / "services" / "storage.py"
    spec = importlib.util.spec_from_file_location("storage_real_para_teste", caminho)
    assert spec is not None and spec.loader is not None
    modulo = importlib.util.module_from_spec(spec)
    with patch("minio.Minio"):  # o módulo instancia um singleton no import
        spec.loader.exec_module(modulo)
    return modulo


def test_storage_indisponivel_marca_a_flag() -> None:
    """Endpoint fora do ar não vira exceção de boot, mas também não passa por bom."""
    modulo = _storage_real()

    class ClienteMorto:
        def bucket_exists(self, _bucket: str) -> bool:
            raise ConnectionError("connection refused")

    modulo.Minio = lambda *a, **k: ClienteMorto()

    assert modulo.StorageService().disponivel is False


def test_storage_no_ar_marca_a_flag() -> None:
    modulo = _storage_real()

    class ClienteVivo:
        def bucket_exists(self, _bucket: str) -> bool:
            return True

    modulo.Minio = lambda *a, **k: ClienteVivo()

    assert modulo.StorageService().disponivel is True


@pytest.mark.asyncio
async def test_seed_de_imagens_sai_quando_o_storage_esta_fora(monkeypatch: pytest.MonkeyPatch) -> None:
    """Sem storage o seed devolve tudo como pulado, sem tentar upload nenhum."""
    assets = RAIZ / "assets" / "exercises"
    if not assets.is_dir():
        pytest.skip("diretório de imagens ausente neste checkout")

    class StorageFora:
        disponivel = False

        def __getattr__(self, nome: str):  # pragma: no cover - só roda se o guard falhar
            raise AssertionError(f"seed tocou no storage indisponível: {nome}")

    monkeypatch.setattr(sys.modules["app.services.storage"], "storage", StorageFora())

    atualizados, pulados, nao_achados, total = await seed_images(assets_dir=assets, dry_run=False, force=True)

    assert atualizados == 0
    assert nao_achados == 0
    assert pulados == total
    assert total > 0
