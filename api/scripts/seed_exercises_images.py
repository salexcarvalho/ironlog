#!/usr/bin/env python3
"""Seed de imagens de exercícios → MinIO → PostgreSQL.

Lê imagens de `assets/exercises/` (ou o diretório passado via --dir),
faz upload para o bucket MinIO e atualiza a coluna `image_asset` de
cada exercício correspondente.

Convenção de nomes de arquivo
------------------------------
O nome do arquivo (sem extensão) deve bater com o `name` do exercício
no banco, OU você pode usar um mapeamento explícito (EXERCISE_MAP abaixo).

Exemplos de nomes aceitos:
    supino_reto_barra.jpg       → "Supino Reto com Barra"
    leg_press.png               → "Leg Press"
    agachamento_livre.webp      → "Agachamento Livre"

Uso
----
    # Modo interativo (usa mapeamento interno)
    python scripts/seed_exercises_images.py

    # Apontar para diretório customizado
    python scripts/seed_exercises_images.py --dir /caminho/para/imagens

    # Dry-run (apenas mostra o que faria, sem escrever nada)
    python scripts/seed_exercises_images.py --dry-run

    # Via Docker
    docker compose exec api python scripts/seed_exercises_images.py
"""

import argparse
import asyncio
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import select, update

from app.core.database import async_session_factory
from app.models.exercise import ExerciseModel

# ── Extensões de imagem aceitas ─────────────────────────────────────────────
VALID_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}

# ── Mapeamento explícito: nome do arquivo (sem ext) → name no banco ─────────
# Deixe em branco ({}) para usar apenas correspondência por slug automática.
EXERCISE_MAP: dict[str, str] = {
    # Costas (mg_back)
    "pullover_halter": "Pullover com Halter",
    "puxada_frontal": "Puxada Frontal",
    "puxada_frontal_fechada": "Puxada Frontal Fechada",
    "puxada_supinada": "Puxada Supinada",
    "remada_baixa_triangulo": "Remada Baixa (Triângulo)",
    "remada_cavalinho": "Remada Cavalinho",
    "remada_curvada_supinada": "Remada Curvada Supinada",
    "remada_curvada_barra": "Remada Curvada com Barra",
    "remada_sentada_polia": "Remada Sentada (Polia)",
    "remada_unilateral_halter": "Remada Unilateral com Halter",
    # Bíceps (mg_biceps)
    "barra_fixa_supinada": "Barra Fixa Supinada",
    "rosca_alternada": "Rosca Alternada",
    "rosca_concentrada": "Rosca Concentrada",
    "rosca_direta": "Rosca Direta",
    "rosca_inclinada": "Rosca Inclinada",
    "rosca_martelo": "Rosca Martelo",
    "rosca_scott": "Rosca Scott",
    "rosca_zottman": "Rosca Zottman",
    "rosca_na_polia": "Rosca na Polia",
    "spider_curl": "Spider Curl",
    # Cardio (mg_cardio)
    "ciclismo": "Ciclismo",
    "corrida": "Corrida",
    "eliptico": "Elíptico",
    "hiit": "HIIT",
    "pular_corda": "Pular Corda",
    "remo_indoor": "Remo Indoor",
    # Peito (mg_chest)
    "chest_press_maquina": "Chest Press Máquina",
    "crossover": "Crossover",
    "crucifixo_halteres": "Crucifixo com Halteres",
    "flexao_braco": "Flexão de Braço",
    "voador": "Peck Deck (Voador)",
    "supino_declinado_barra": "Supina Declinada com Barra",
    "supino_inclinado_barra": "Supina Inclinada com Barra",
    "supino_inclinado_halteres": "Supina Inclinada com Halteres",
    "supino_reto_barra": "Supina Reta com Barra",
    "supino_reto_halteres": "Supina Reta com Halteres",
    # Core (mg_core)
    "abdominal_bicicleta": "Abdominal Bicicleta",
    "abdominal_crunch": "Abdominal Crunch",
    "abdominal_na_polia": "Abdominal na Polia",
    "alongamento_dinamico": "Alongamento Dinâmico",
    "bird_dog": "Bird Dog",
    "cat_cow": "Cat-Cow",
    "dead_bug": "Dead Bug",
    "elevacao_pernas": "Elevação de Pernas",
    "mobilidade_quadril": "Fluxo de Mobilidade de Quadril",
    "pallof_press": "Pallof Press",
    "prancha_frontal": "Prancha Frontal",
    "prancha_lateral": "Prancha Lateral",
    "rotacao_toracica": "Rotação Torácica",
    "russian_twist": "Russian Twist",
    "greatest_stretch": "World's Greatest Stretch",
    # Pernas (mg_legs)
    "afundo_passada": "Afundo / Passada",
    "agachamento_frontal": "Agachamento Frontal",
    "agachamento_livre": "Agachamento Livre",
    "bulgarian_split_squat": "Bulgarian Split Squat",
    "cadeira_extensora": "Cadeira Extensora",
    "cadeira_flexora": "Cadeira Flexora",
    "hack_squat": "Hack Squat",
    "leg_press_45": "Leg Press 45°",
    "mesa_flexora": "Mesa Flexora",
    "panturrilha_sentado": "Panturrilha Sentado",
    "panturrilha_em_pe": "Panturrilha em Pé",
    "rdl": "RDL (Romanian Deadlift)",
    "sissy_squat": "Sissy Squat",
    "stiff": "Stiff",
    # Ombros (mg_shoulders)
    "arnold_press": "Arnold Press",
    "crucifixo_inverso": "Crucifixo Inverso",
    "desenvolvimento_militar": "Desenvolvimento Militar",
    "desenvolvimento_maquina": "Desenvolvimento Máquina",
    "desenvolvimento_halteres": "Desenvolvimento com Halteres",
    "elevacao_frontal": "Elevação Frontal",
    "elevacao_lateral": "Elevação Lateral",
    "face_pull": "Face Pull",
    "landmine_press": "Landmine Press",
    "remada_alta": "Remada Alta",
    # Tríceps (mg_triceps)
    "flexao_diamante": "Flexão Diamante",
    "jm_press": "JM Press",
    "mergulho_paralelas": "Mergulho / Paralelas",
    "supino_fechado": "Supina Fechada",
    "triceps_banco": "Tríceps Banco",
    "triceps_coice": "Tríceps Coice",
    "triceps_corda": "Tríceps Corda",
    "triceps_frances": "Tríceps Francês",
    "triceps_pulley": "Tríceps Pulley",
    "triceps_testa": "Tríceps Testa",
}

# ── Bucket prefix para exercícios ────────────────────────────────────────────
OBJECT_PREFIX = "exercises/"


def slug_from_name(name: str) -> str:
    """Transforma 'Supino Reto com Barra' → 'supino_reto_com_barra'."""
    import re

    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


def normalize_image_stem(file_path: Path) -> str:
    """Normaliza o stem para suportar nomes com extensão duplicada.

    Exemplo: barra_fixa_supinada.png.png -> barra_fixa_supinada
    """
    stem = file_path.stem
    while True:
        nested_ext = Path(stem).suffix.lower()
        if nested_ext in VALID_EXTS:
            stem = Path(stem).stem
            continue
        break
    return stem


def content_type_from_ext(ext: str) -> str:
    return {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".webp": "image/webp",
        ".gif": "image/gif",
    }.get(ext.lower(), "application/octet-stream")


async def seed_images(
    assets_dir: Path,
    dry_run: bool,
    force: bool,
) -> tuple[int, int, int, int]:
    """Fluxo principal de seed.

    Returns:
        (updated, skipped, not_found, total_images)
    """
    print("\n🏋️  IronLog — Exercise Image Seeder")
    print(f"   Diretório : {assets_dir}")
    print(f"   Dry-run   : {'SIM (nada será gravado)' if dry_run else 'NÃO — gravar no banco e MinIO'}")
    print(f"   Force     : {'SIM — sobrescrever image_asset existente' if force else 'NÃO'}")
    print()

    if not assets_dir.exists():
        print(f"❌  Diretório não encontrado: {assets_dir}")
        print("    Crie o diretório e adicione as imagens dos exercícios.")
        return (0, 0, 0, 0)

    # Coletar arquivos de imagem
    image_files = [f for f in sorted(assets_dir.iterdir()) if f.is_file() and f.suffix.lower() in VALID_EXTS]

    if not image_files:
        print(f"⚠️   Nenhuma imagem encontrada em {assets_dir}")
        return (0, 0, 0, 0)

    print(f"📂  {len(image_files)} imagem(ns) encontrada(s)\n")

    storage_service = None
    if not dry_run:
        from app.services.storage import storage as storage_service

        # Storage fora do ar não é motivo para segurar o boot. Cada `put_object`
        # contra endpoint inacessível esgota os retries do urllib3 antes de
        # levantar, e são 46 arquivos: o seed rodava dentro do lifespan, então a
        # API só passava a aceitar conexão minutos depois. Sai agora e o boot
        # segue; a imagem entra na próxima subida com o storage no ar.
        if not storage_service.disponivel:
            print("⚠️   Storage indisponível — upload de imagens pulado.")
            return (0, len(image_files), 0, len(image_files))

    async with async_session_factory() as session:
        # Carregar todos os exercícios uma vez
        result = await session.execute(select(ExerciseModel))
        exercises = result.scalars().all()

        # Índices: name → exercise, slug → exercise, e id → exercise
        name_index: dict[str, ExerciseModel] = {e.name: e for e in exercises}
        slug_index: dict[str, ExerciseModel] = {slug_from_name(e.name): e for e in exercises}
        id_index: dict[str, ExerciseModel] = {e.id: e for e in exercises}

        updated = 0
        skipped = 0
        not_found = 0

        for img_path in image_files:
            stem = normalize_image_stem(img_path)
            ext = img_path.suffix.lower()
            content_type = content_type_from_ext(ext)

            # Arquivos vindos da free-exercise-db chegam como `{ex_id}_{frame}`
            # (ver scripts/import_free_exercise_db.py). Casar por id é mais
            # robusto que por nome, que quebra assim que o exercício é renomeado.
            # Só o frame 0 vira `image_asset`; o frame 1 sobe para o storage e
            # fica disponível para a animação de duas posições.
            frame: int | None = None
            base, _, suffix = stem.rpartition("_")
            if base in id_index and suffix.isdigit():
                exercise = id_index[base]
                frame = int(suffix)
            elif stem in id_index:
                exercise = id_index[stem]
            else:
                # Sem id, tenta nome mapeado e depois slug automático.
                exercise_name = EXERCISE_MAP.get(stem)
                exercise = name_index.get(exercise_name) if exercise_name else slug_index.get(stem)

            if exercise is None:
                print(f"  ⚠️  [{stem}] → Exercício não encontrado no banco — pulando")
                not_found += 1
                continue

            # Só o frame 0 (ou arquivo sem frame) alimenta `image_asset`.
            sets_asset = frame in (None, 0)

            # Verificar se já tem imagem e não forçar sobrescrita
            if sets_asset and exercise.image_asset and not dry_run and not force:
                print(f"  ⏭️  [{exercise.name}] → Já tem image_asset, pulando")
                skipped += 1
                continue

            print(f"  📸  [{exercise.name}]")
            print(f"       Arquivo : {img_path.name}")

            if dry_run:
                print("       [DRY-RUN] Faria upload e atualizaria image_asset")
                updated += 1
                continue

            # Upload para MinIO
            file_bytes = img_path.read_bytes()
            frame_suffix = "" if frame is None else f"_{frame}"
            object_name = f"{OBJECT_PREFIX}{exercise.id}{frame_suffix}{ext}"

            try:
                import io as _io

                from minio.error import S3Error

                # Upload direto com nome canônico (exercise.id + ext)
                stream = _io.BytesIO(file_bytes)
                storage_service.client.put_object(
                    storage_service.bucket,
                    object_name,
                    stream,
                    length=len(file_bytes),
                    content_type=content_type,
                )
                protocol = "https" if os.getenv("MINIO_SECURE", "false").lower() == "true" else "http"
                endpoint = os.getenv(
                    "MINIO_PUBLIC_ENDPOINT",
                    os.getenv("MINIO_ENDPOINT", "localhost:9000"),
                )
                public_url = f"{protocol}://{endpoint}/{storage_service.bucket}/{object_name}"

                # Atualizar no banco — apenas o frame que representa o exercício.
                if sets_asset:
                    await session.execute(
                        update(ExerciseModel).where(ExerciseModel.id == exercise.id).values(image_asset=public_url)
                    )
                    await session.flush()

                print(f"       URL     : {public_url}")
                print("       ✅  Atualizado com sucesso")
                updated += 1

            except S3Error as e:
                print(f"       ❌  Erro MinIO: {e}")
            except Exception as e:
                print(f"       ❌  Erro inesperado: {e}")

        if not dry_run:
            await session.commit()

    print("\n" + "─" * 55)
    print(f"  ✅ Atualizados : {updated}")
    print(f"  ⏭️  Pulados     : {skipped}")
    print(f"  ❌ Não achados : {not_found}")
    print(f"  Total imagens : {len(image_files)}")
    print("─" * 55)
    if dry_run:
        print("\n  [DRY-RUN] Nada foi gravado. Remova --dry-run para executar.")
    else:
        print("\n  🎉 Seed de imagens concluído!\n")
    return (updated, skipped, not_found, len(image_files))


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed de imagens de exercícios → MinIO → PostgreSQL")
    parser.add_argument(
        "--dir",
        type=Path,
        default=Path(__file__).parent.parent / "assets" / "exercises",
        help="Diretório com as imagens dos exercícios (default: api/assets/exercises/)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Apenas simula; não grava nada no banco nem no MinIO",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Sobrescreve image_asset existente quando houver",
    )
    args = parser.parse_args()
    updated, skipped, not_found, total = asyncio.run(seed_images(args.dir, args.dry_run, args.force))
    if total == 0:
        sys.exit(1)
    if not args.dry_run and updated == 0 and not_found > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
