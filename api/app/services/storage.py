import io
import json
import os
import uuid
from datetime import UTC
from io import BytesIO

from minio import Minio
from minio.error import S3Error

try:
    from urllib3.exceptions import HTTPError as _Urllib3HTTPError
except ImportError:  # pragma: no cover
    _Urllib3HTTPError = OSError  # type: ignore[misc,assignment]

# Leitura básica de variáveis de ambiente - na refatoração real use o pydantic Settings (core/config.py)
MINIO_ENDPOINT = os.getenv("MINIO_ENDPOINT", "localhost:9000")
MINIO_PUBLIC_ENDPOINT = os.getenv("MINIO_PUBLIC_ENDPOINT", MINIO_ENDPOINT)
MINIO_ACCESS_KEY = os.getenv("MINIO_ACCESS_KEY", "admin")
MINIO_SECRET_KEY = os.getenv("MINIO_SECRET_KEY", "minioadmin123")
MINIO_SECURE = os.getenv("MINIO_SECURE", "false").lower() == "true"
DEFAULT_BUCKET = os.getenv("MINIO_DEFAULT_BUCKET", "ironlog-media")


def _build_url(object_name: str) -> str:
    """Build public URL for an object."""
    protocol = "https" if MINIO_SECURE else "http"
    return f"{protocol}://{MINIO_PUBLIC_ENDPOINT}/{DEFAULT_BUCKET}/{object_name}"


class StorageService:
    def __init__(self):
        self.client = Minio(
            MINIO_ENDPOINT,
            access_key=MINIO_ACCESS_KEY,
            secret_key=MINIO_SECRET_KEY,
            secure=MINIO_SECURE,
        )
        self.bucket = DEFAULT_BUCKET
        # `disponivel` registra se o storage respondeu no boot. Sem esse sinal,
        # quem depende dele descobre que está fora um objeto por vez, e cada
        # tentativa esgota os retries do urllib3 antes de desistir. O seed de
        # imagens roda dentro do lifespan: 46 uploads contra uma porta recusada
        # atrasavam em minutos o instante em que a API aceita a primeira conexão.
        self.disponivel = self._ensure_bucket()

    def _ensure_bucket(self) -> bool:
        """Verifica se o bucket da aplicação existe. Caso não, crie-o.

        Returns:
            True se o storage respondeu; False se está inacessível.
        """
        try:
            if not self.client.bucket_exists(self.bucket):
                self.client.make_bucket(self.bucket)
                # Configurar a policy como pública para leitura (download) diretamente
                policy = {
                    "Version": "2012-10-17",
                    "Statement": [
                        {
                            "Effect": "Allow",
                            "Principal": "*",
                            "Action": ["s3:GetObject"],
                            "Resource": [f"arn:aws:s3:::{self.bucket}/*"],
                        }
                    ],
                }
                self.client.set_bucket_policy(self.bucket, json.dumps(policy))
        except (S3Error, OSError, ConnectionError, TimeoutError, _Urllib3HTTPError) as e:
            # Catch MinIO S3 errors and network connectivity errors (including urllib3's
            # MaxRetryError/NewConnectionError) so the app can start when storage is
            # unavailable in dev or CI environments.
            print(f"Warning: could not ensure storage bucket '{self.bucket}': {e}")
            return False
        return True

    def upload_file(self, file_content: bytes, filename: str, content_type: str = "image/jpeg") -> str:
        """
        Usa o Minio Client para subir um arquivo na nuvem.
        Retorna a URL pública gerada para acessar o arquivo.
        """
        ext = filename.split(".")[-1] if "." in filename else "jpg"
        unique_name = f"{uuid.uuid4().hex}.{ext}"

        try:
            stream = io.BytesIO(file_content)
            length = len(file_content)
            self.client.put_object(self.bucket, unique_name, stream, length=length, content_type=content_type)
            # Retornar a URL baseada no endpoint
            return _build_url(unique_name)

        except S3Error as e:
            print(f"Erro ao subir arquivo {filename}: {e}")
            raise e

    def upload_to(self, object_name: str, file_content: bytes, content_type: str = "image/jpeg") -> str:
        """Upload file to a specific object key (full path)."""
        try:
            stream = BytesIO(file_content)
            self.client.put_object(
                self.bucket,
                object_name,
                stream,
                length=len(file_content),
                content_type=content_type,
            )
            return _build_url(object_name)
        except S3Error as e:
            print(f"Erro ao subir arquivo para {object_name}: {e}")
            raise e

    def upload_and_resize(
        self,
        object_name: str,
        file_content: bytes,
        content_type: str = "image/jpeg",
        sizes: list[tuple[int, int, str]] | None = None,
    ) -> dict[str, str]:
        """Upload file and optionally generate resized variants.

        Args:
            object_name: Base object key (e.g., 'brands/gym123/app/icon-1024.png')
            file_content: Image bytes
            content_type: MIME type
            sizes: List of (width, height, suffix) tuples for variants.
                   Example: [(192, 192, '-192'), (512, 512, '-512')]

        Returns:
            Dict mapping suffix → URL. Base image maps to 'default'.
        """
        urls: dict[str, str] = {}

        # Upload base image
        self.upload_to(object_name, file_content, content_type)
        base_path = object_name.rsplit(".", 1)[0] if "." in object_name else object_name
        urls["default"] = _build_url(object_name)

        # Generate resized variants using Pillow
        if sizes:
            try:
                from PIL import Image

                img = Image.open(BytesIO(file_content))

                for width, height, suffix in sizes:
                    resized = img.copy()
                    resized.thumbnail((width, height), Image.LANCZOS)
                    # Ensure exact square for icons
                    if width == height and resized.size != (width, height):
                        # Center crop to exact square
                        from PIL import ImageOps

                        resized = ImageOps.fit(resized, (width, height), method=Image.LANCZOS)

                    buf = BytesIO()
                    resized.save(buf, format="PNG")
                    variant_name = f"{base_path}{suffix}.png"
                    self.upload_to(variant_name, buf.getvalue(), "image/png")
                    urls[suffix] = _build_url(variant_name)
            except ImportError:
                # Pillow not installed — skip resize, just upload base
                print("Warning: Pillow not available, skipping resize")
            except Exception as e:
                print(f"Warning: Resize failed: {e}")

        return urls

    def update_manifest(self, gym_id: str, version: str, asset_paths: dict[str, str]) -> str:
        """Create or update _manifest.json for a gym's branding assets.

        Args:
            gym_id: The gym identifier
            version: brand_version string (e.g., "v3")
            asset_paths: Dict mapping asset_type → object_key

        Returns:
            Public URL of the manifest
        """
        from datetime import datetime

        manifest = {
            "version": version,
            "updated_at": datetime.now(UTC).isoformat(),
            "gym_id": gym_id,
            "assets": asset_paths,
        }

        object_name = f"brands/{gym_id}/_manifest.json"
        manifest_bytes = json.dumps(manifest, indent=2).encode("utf-8")
        self.upload_to(object_name, manifest_bytes, "application/json")
        return _build_url(object_name)

    def delete_prefix(self, prefix: str) -> int:
        """Delete all objects under a given prefix.

        Args:
            prefix: Object key prefix (e.g., 'brands/gym123/')

        Returns:
            Number of deleted objects
        """
        deleted = 0
        try:
            objects = self.client.list_objects(self.bucket, prefix=prefix, recursive=True)
            for obj in objects:
                self.client.remove_object(self.bucket, obj.object_name)
                deleted += 1
        except S3Error as e:
            print(f"Erro ao deletar prefixo {prefix}: {e}")
        return deleted

    def delete_file(self, object_name: str):
        """Remove o arquivo do bucket dado o nomedo objeto ou url."""
        try:
            # Extrair key da URL se foi passada como parâmetro
            if object_name.startswith("http"):
                object_name = object_name.split(f"/{self.bucket}/")[-1]

            self.client.remove_object(self.bucket, object_name)
        except S3Error as e:
            print(f"Erro ao remover o arquivo {object_name}: {e}")


storage = StorageService()
