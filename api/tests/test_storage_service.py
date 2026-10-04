"""IronLog API — Serviço de armazenamento (MinIO).

`app/services/storage.py` estava em 0% de cobertura: o `conftest` substitui o
módulo inteiro por um mock antes de qualquer import, para que subir a app não
exija um MinIO de pé. O efeito colateral é que o código real nunca rodava — e é
ele que sustenta o upload de logo e ícone do white-label.

Aqui o módulo real é carregado do arquivo, contornando o mock, e recebe um
cliente MinIO falso. O que se testa é a lógica que o serviço tem de próprio:
montagem de chave e URL, geração de variantes redimensionadas, manifesto e
remoção por prefixo.
"""

from __future__ import annotations

import importlib.util
import io
import json
import sys
from pathlib import Path

import pytest

pytest.importorskip("PIL")

from PIL import Image

MODULE_PATH = Path(__file__).resolve().parent.parent / "app" / "services" / "storage.py"


def _load_real_storage_module():
    """Carrega o módulo real, ignorando o mock que o conftest instalou.

    `importlib` a partir do caminho do arquivo não consulta `sys.modules`, então
    o mock de `app.services.storage` continua valendo para o resto da suíte.
    """
    spec = importlib.util.spec_from_file_location("_real_storage_for_tests", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class FakeMinioClient:
    """Cliente MinIO de mentira que guarda os objetos em memória."""

    def __init__(self, *args, **kwargs):
        self.objects: dict[str, tuple[bytes, str]] = {}
        self.buckets: set[str] = set()
        self.policies: dict[str, str] = {}

    # ── API usada pelo StorageService ──

    def bucket_exists(self, bucket: str) -> bool:
        return bucket in self.buckets

    def make_bucket(self, bucket: str) -> None:
        self.buckets.add(bucket)

    def set_bucket_policy(self, bucket: str, policy: str) -> None:
        self.policies[bucket] = policy

    def put_object(self, bucket, object_name, data, length, content_type="application/octet-stream", **kw):
        self.objects[object_name] = (data.read(), content_type)

    def remove_object(self, bucket, object_name) -> None:
        self.objects.pop(object_name, None)

    def list_objects(self, bucket, prefix="", recursive=False):
        class _Obj:
            def __init__(self, name):
                self.object_name = name

        return [_Obj(name) for name in list(self.objects) if name.startswith(prefix)]


@pytest.fixture()
def storage(monkeypatch):
    """StorageService real com um cliente falso por baixo."""
    module = _load_real_storage_module()
    monkeypatch.setattr(module, "Minio", FakeMinioClient)
    service = module.StorageService()
    return service, module


def _png_bytes(size: tuple[int, int] = (1024, 1024), color: str = "#FF6B35") -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", size, color).save(buffer, "PNG")
    return buffer.getvalue()


# ── Bucket ──


def test_cria_o_bucket_quando_ele_nao_existe(storage):
    service, _ = storage
    assert service.bucket in service.client.buckets
    assert service.client.policies, "o bucket precisa de policy de leitura pública"


# ── Upload simples ──


def test_upload_file_gera_chave_unica(storage):
    service, _ = storage
    primeira = service.upload_file(_png_bytes((8, 8)), "logo.png", "image/png")
    segunda = service.upload_file(_png_bytes((8, 8)), "logo.png", "image/png")

    assert primeira != segunda, "dois uploads do mesmo nome não podem colidir — um sobrescreveria o outro"
    assert len(service.client.objects) == 2


def test_upload_file_preserva_a_extensao(storage):
    service, _ = storage
    url = service.upload_file(_png_bytes((8, 8)), "icone.png", "image/png")
    assert url.endswith(".png"), url


def test_upload_to_usa_a_chave_informada(storage):
    service, _ = storage
    chave = "brands/gym123/app/icon-1024.png"
    url = service.upload_to(chave, _png_bytes((8, 8)), "image/png")

    assert chave in service.client.objects
    assert url.endswith(chave)


def test_url_publica_usa_o_endpoint_publico(storage):
    service, module = storage
    url = service.upload_to("brands/x/logo.png", _png_bytes((8, 8)), "image/png")
    assert module.MINIO_PUBLIC_ENDPOINT in url
    assert f"/{service.bucket}/" in url


# ── Redimensionamento ──


def test_upload_and_resize_gera_as_variantes_pedidas(storage):
    service, _ = storage
    urls = service.upload_and_resize(
        "brands/gym123/app/icon-1024.png",
        _png_bytes((1024, 1024)),
        "image/png",
        sizes=[(192, 192, "-192"), (512, 512, "-512")],
    )

    assert set(urls) >= {"default", "-192", "-512"}
    assert "brands/gym123/app/icon-1024-192.png" in service.client.objects
    assert "brands/gym123/app/icon-1024-512.png" in service.client.objects


def test_as_variantes_saem_no_tamanho_certo(storage):
    service, _ = storage
    service.upload_and_resize(
        "brands/gym123/app/icon.png",
        _png_bytes((1024, 1024)),
        "image/png",
        sizes=[(192, 192, "-192")],
    )

    conteudo, _ = service.client.objects["brands/gym123/app/icon-192.png"]
    assert Image.open(io.BytesIO(conteudo)).size == (192, 192)


def test_sem_sizes_so_a_imagem_base_e_enviada(storage):
    service, _ = storage
    urls = service.upload_and_resize("brands/x/logo.png", _png_bytes((64, 64)), "image/png")

    assert list(urls) == ["default"]
    assert len(service.client.objects) == 1


# ── Manifesto ──


def test_manifesto_registra_versao_e_assets(storage):
    service, _ = storage
    url = service.update_manifest(
        "gym123",
        "v3",
        {"app_icon": "https://cdn/icon.png", "logo": "https://cdn/logo.png"},
    )

    chave = next(k for k in service.client.objects if k.endswith(".json"))
    conteudo, content_type = service.client.objects[chave]
    manifesto = json.loads(conteudo)

    assert content_type == "application/json"
    assert manifesto["version"] == "v3"
    assert manifesto["assets"]["app_icon"] == "https://cdn/icon.png"
    assert url.endswith(chave)


# ── Remoção ──


def test_delete_prefix_remove_so_o_prefixo(storage):
    service, _ = storage
    service.upload_to("brands/gym123/logo.png", _png_bytes((8, 8)), "image/png")
    service.upload_to("brands/gym123/icon.png", _png_bytes((8, 8)), "image/png")
    service.upload_to("brands/outra/logo.png", _png_bytes((8, 8)), "image/png")

    removidos = service.delete_prefix("brands/gym123/")

    assert removidos == 2
    assert "brands/outra/logo.png" in service.client.objects, "reset de uma academia não pode apagar a marca de outra"


def test_delete_file_remove_um_objeto(storage):
    service, _ = storage
    service.upload_to("brands/x/logo.png", _png_bytes((8, 8)), "image/png")

    service.delete_file("brands/x/logo.png")

    assert "brands/x/logo.png" not in service.client.objects


def test_delete_prefix_sem_correspondencia_devolve_zero(storage):
    service, _ = storage
    assert service.delete_prefix("brands/inexistente/") == 0
