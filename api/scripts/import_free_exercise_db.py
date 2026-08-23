#!/usr/bin/env python3
"""Importa ilustrações da free-exercise-db para os exercícios sem arte própria.

Contexto: 46 dos 85 exercícios do catálogo têm ilustração vetorial própria
(``assets/exercises``). Os demais caíam num ícone genérico de modalidade. Em vez
de gerar as 39 restantes, usamos a `free-exercise-db`, que está sob **Unlicense
(domínio público)** — sem exigência de atribuição nem share-alike, o que importa
porque o IronLog é revendido com marca de terceiros (white-label).

As fotos da biblioteca não têm o mesmo registro visual das ilustrações próprias
(foto de academia real vs. arte isométrica). A decisão de conviver com os dois
estilos foi tomada conscientemente para não descartar as 46 já produzidas.

Cada exercício da biblioteca traz **dois frames** (posição inicial e final), o
que habilita a animação de 2 frames descrita em ``docs/ASSETS.md``.

Uso:
    python scripts/import_free_exercise_db.py            # baixa o que falta
    python scripts/import_free_exercise_db.py --force    # rebaixa tudo
    python scripts/import_free_exercise_db.py --check    # só relata
"""

from __future__ import annotations

import argparse
import io
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from PIL import Image

RAW_BASE = "https://raw.githubusercontent.com/yuhonas/free-exercise-db/main"
DATASET_URL = f"{RAW_BASE}/dist/exercises.json"
IMAGE_BASE = f"{RAW_BASE}/exercises"

SIZE = (512, 512)
QUALITY = 82

ROOT = Path(__file__).resolve().parent.parent
DST = ROOT / "assets" / "exercises_lib"

# Mapeamento explícito: id do exercício no IronLog -> id na free-exercise-db.
# Escrito à mão e conferido um a um; nomes parecidos escondem movimentos
# diferentes (ex.: "Landmine 180s" é rotação, não desenvolvimento).
MAPPING: dict[str, str] = {
    # ── Pernas ──
    "ex_squat_barbell": "Barbell_Squat",
    "ex_front_squat": "Front_Barbell_Squat",
    "ex_leg_press": "Leg_Press",
    "ex_leg_extension": "Leg_Extensions",
    "ex_leg_curl_lying": "Lying_Leg_Curls",
    "ex_leg_curl_seated": "Seated_Leg_Curl",
    "ex_stiff": "Stiff-Legged_Barbell_Deadlift",
    "ex_rdl": "Romanian_Deadlift",
    "ex_lunge": "Barbell_Lunge",
    # Bulgarian é o split squat com pé traseiro elevado; a biblioteca só tem
    # a versão no plano, que é o movimento mais próximo disponível.
    "ex_bulgarian_split": "Split_Squat_with_Dumbbells",
    "ex_calf_raise_standing": "Standing_Calf_Raises",
    "ex_calf_raise_seated": "Seated_Calf_Raise",
    "ex_hack_squat": "Hack_Squat",
    "ex_sissy_squat": "Weighted_Sissy_Squat",
    # ── Ombros ──
    "ex_ohp_barbell": "Standing_Military_Press",
    "ex_ohp_dumbbell": "Dumbbell_Shoulder_Press",
    "ex_lateral_raise": "Side_Lateral_Raise",
    "ex_front_raise": "Front_Dumbbell_Raise",
    "ex_reverse_fly": "Reverse_Flyes",
    "ex_arnold_press": "Arnold_Dumbbell_Press",
    "ex_usher": "Upright_Barbell_Row",
    "ex_face_pull": "Face_Pull",
    "ex_shoulder_press_machine": "Machine_Shoulder_Military_Press",
    # Não há "landmine press" na biblioteca; o jammer é o movimento de empurrar
    # com a barra no landmine, mais próximo que o "180s" (que é rotação).
    "ex_landmine_press": "Landmine_Linear_Jammer",
    # ── Tríceps ──
    "ex_triceps_pushdown": "Triceps_Pushdown",
    "ex_rope_pushdown": "Triceps_Pushdown_-_Rope_Attachment",
    "ex_skull_crusher": "Lying_Triceps_Press",
    "ex_overhead_extension": "Seated_Triceps_Press",
    "ex_close_grip_bench": "Close-Grip_Barbell_Bench_Press",
    "ex_dips": "Dips_-_Triceps_Version",
    "ex_kickback": "Tricep_Dumbbell_Kickback",
    "ex_diamond_pushup": "Push-Ups_-_Close_Triceps_Position",
    "ex_bench_dips": "Bench_Dips",
    "ex_jm_press": "JM_Press",
    # ── Core / mobilidade ──
    "ex_plank": "Plank",
    "ex_side_plank": "Side_Bridge",
    "ex_russian_twist": "Russian_Twist",
    "ex_worlds_greatest_stretch": "Worlds_Greatest_Stretch",
    # ex_thoracic_rotation não tem equivalente na biblioteca; segue com o
    # ícone de modalidade até ganhar arte própria.
    # ── Adicionados ao catálogo a partir da própria biblioteca ──
    # O seed não tinha levantamento terra, barra fixa pronada, encolhimento
    # nem nada de glúteo/adutor — lacunas grandes para um app de academia.
    "ex_deadlift": "Barbell_Deadlift",
    "ex_pullup": "Pullups",
    "ex_shrug_barbell": "Barbell_Shrug",
    "ex_shrug_dumbbell": "Dumbbell_Shrug",
    "ex_back_extension": "Hyperextensions_Back_Extensions",
    "ex_power_clean": "Power_Clean",
    "ex_sumo_deadlift": "Sumo_Deadlift",
    "ex_hip_thrust": "Barbell_Hip_Thrust",
    "ex_glute_bridge": "Barbell_Glute_Bridge",
    "ex_sumo_squat": "Plie_Dumbbell_Squat",
    "ex_hip_abduction": "Thigh_Abductor",
    "ex_hip_adduction": "Thigh_Adductor",
    "ex_good_morning": "Good_Morning",
    "ex_step_up": "Step-up_with_Knee_Raise",
    "ex_decline_dumbbell": "Decline_Dumbbell_Bench_Press",
    "ex_reverse_curl": "Reverse_Barbell_Curl",
    "ex_mountain_climber": "Mountain_Climbers",
    "ex_ab_wheel": "Ab_Roller",
    "ex_hanging_leg_raise": "Hanging_Leg_Raise",
    "ex_stairmaster": "Stairmaster",
    "ex_treadmill_walk": "Walking_Treadmill",
    "ex_farmers_walk": "Farmers_Walk",
}


def fetch(url: str, attempts: int = 5) -> bytes:
    """Baixa ``url``, com retry — raw.githubusercontent derruba conexão sob rajada."""
    request = urllib.request.Request(url, headers={"User-Agent": "ironlog-asset-import"})
    last: Exception | None = None
    for attempt in range(attempts):
        try:
            with urllib.request.urlopen(request, timeout=60) as response:  # noqa: S310 - URL fixa
                return response.read()
        except (urllib.error.URLError, TimeoutError, ConnectionError) as exc:
            last = exc
            if attempt < attempts - 1:
                time.sleep(1.5 * (attempt + 1))
    raise last  # type: ignore[misc]


def _edge_color(image: Image.Image, row: int) -> tuple[int, int, int]:
    """Cor média de uma linha, usada para preencher as bordas sem barra preta."""
    strip = image.crop((0, row, image.width, row + 1)).resize((1, 1), Image.LANCZOS)
    return strip.getpixel((0, 0))  # type: ignore[return-value]


def to_square_webp(raw: bytes) -> Image.Image:
    """Encaixa a foto paisagem (850x567) num quadrado 512x512 sem cortar.

    Recortar o centro parecia natural, mas decepa as extremidades justamente
    nos exercícios horizontais — na prancha os pés ficavam fora do quadro, que
    é o oposto do que a imagem precisa mostrar. Aqui a foto inteira entra e as
    faixas que sobram acima e abaixo recebem a cor média da borda vizinha, de
    modo que a emenda não lê como tarja.
    """
    image = Image.open(io.BytesIO(raw)).convert("RGB")
    scale = SIZE[0] / image.width
    scaled = image.resize((SIZE[0], max(1, round(image.height * scale))), Image.LANCZOS)

    if scaled.height >= SIZE[1]:
        top = (scaled.height - SIZE[1]) // 2
        return scaled.crop((0, top, SIZE[0], top + SIZE[1]))

    canvas = Image.new("RGB", SIZE, _edge_color(scaled, 0))
    offset = (SIZE[1] - scaled.height) // 2
    bottom_bar = Image.new("RGB", (SIZE[0], SIZE[1] - offset - scaled.height), _edge_color(scaled, scaled.height - 1))
    canvas.paste(bottom_bar, (0, offset + scaled.height))
    canvas.paste(scaled, (0, offset))
    return canvas


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true", help="rebaixa mesmo se o arquivo existir")
    parser.add_argument("--check", action="store_true", help="não grava; sai com 1 se faltar algo")
    args = parser.parse_args()

    wanted: list[tuple[str, str, int]] = [
        (ex_id, lib_id, frame) for ex_id, lib_id in MAPPING.items() for frame in (0, 1)
    ]
    missing = [t for t in wanted if not (DST / f"{t[0]}_{t[2]}.webp").exists()]

    if args.check:
        if missing:
            print(f"{len(missing)} frame(s) ausente(s) de {len(wanted)}:")
            for ex_id, _, frame in missing[:20]:
                print(f"  {ex_id}_{frame}.webp")
            return 1
        print(f"{len(wanted)} frames presentes.")
        return 0

    DST.mkdir(parents=True, exist_ok=True)

    # Valida o mapeamento contra o dataset antes de baixar imagem alguma.
    dataset = json.loads(fetch(DATASET_URL))
    by_id = {entry["id"]: entry for entry in dataset}
    unknown = sorted({lib for lib in MAPPING.values() if lib not in by_id})
    if unknown:
        print(f"ids inexistentes na free-exercise-db: {unknown}", file=sys.stderr)
        return 1

    todo = wanted if args.force else missing
    done = failed = 0
    for ex_id, lib_id, frame in todo:
        images = by_id[lib_id].get("images") or []
        if frame >= len(images):
            print(f"  {lib_id} não tem frame {frame}", file=sys.stderr)
            failed += 1
            continue
        url = f"{IMAGE_BASE}/{images[frame]}"
        try:
            raw = fetch(url)
        except (urllib.error.URLError, TimeoutError) as exc:
            print(f"  falha em {url}: {exc}", file=sys.stderr)
            failed += 1
            continue
        to_square_webp(raw).save(DST / f"{ex_id}_{frame}.webp", "WEBP", quality=QUALITY, method=6)
        done += 1

    total_bytes = sum(p.stat().st_size for p in DST.glob("*.webp"))
    count = len(list(DST.glob("*.webp")))
    print(f"baixados agora : {done}")
    if failed:
        print(f"falhas         : {failed}")
    print(f"total no destino: {count} frames ({len(MAPPING)} exercícios x 2)")
    print(
        f"peso           : {total_bytes / 1024 / 1024:.1f} MB ({total_bytes / max(count, 1) / 1024:.0f} KB por frame)"
    )

    (DST / "NOTICE.md").write_text(
        "# Origem das imagens\n\n"
        "Frames importados de [free-exercise-db](https://github.com/yuhonas/free-exercise-db), "
        "sob **Unlicense** (domínio público — sem exigência de atribuição).\n\n"
        "O crédito aqui é cortesia, não obrigação legal. Reproduzir com "
        "`python scripts/import_free_exercise_db.py`.\n\n"
        f"`{{ex_id}}_0.webp` = posição inicial, `{{ex_id}}_1.webp` = posição final. "
        f"{len(MAPPING)} exercícios mapeados.\n",
        encoding="utf-8",
    )
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
