#!/usr/bin/env python3
"""Converte as ilustrações de exercício (PNG master) para WebP de distribuição.

As masters em ``assets/exercises`` são PNG 1024x1024 e somam ~69 MB — peso
inviável para app mobile e caro em banda. A arte é vetorial achatada, então
comprime muito bem: 512x512 em WebP q82 fica em ~15 KB por imagem sem perda
visível, ~99% menor no total.

Uso:
    python scripts/optimize_exercise_images.py            # converte o que mudou
    python scripts/optimize_exercise_images.py --force    # reconverte tudo
    python scripts/optimize_exercise_images.py --check    # só relata, não grava
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PIL import Image

SIZE = (512, 512)
QUALITY = 82

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "assets" / "exercises"
DST = ROOT / "assets" / "exercises_webp"


def convert(png: Path, webp: Path) -> None:
    image = Image.open(png).convert("RGB").resize(SIZE, Image.LANCZOS)
    image.save(webp, "WEBP", quality=QUALITY, method=6)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true", help="reconverte mesmo se o WebP for mais novo")
    parser.add_argument("--check", action="store_true", help="não grava; sai com 1 se algo estiver desatualizado")
    args = parser.parse_args()

    if not SRC.is_dir():
        print(f"diretório de origem não encontrado: {SRC}", file=sys.stderr)
        return 1

    masters = sorted(SRC.glob("*.png"))
    if not masters:
        print(f"nenhum PNG em {SRC}", file=sys.stderr)
        return 1

    DST.mkdir(parents=True, exist_ok=True)

    stale: list[Path] = []
    for png in masters:
        webp = DST / f"{png.stem}.webp"
        up_to_date = webp.exists() and webp.stat().st_mtime >= png.stat().st_mtime
        if up_to_date and not args.force:
            continue
        stale.append(png)
        if not args.check:
            convert(png, webp)

    if args.check:
        if stale:
            print(f"{len(stale)} imagem(ns) sem WebP atualizado:")
            for png in stale:
                print(f"  {png.name}")
            return 1
        print(f"{len(masters)} imagens com WebP em dia.")
        return 0

    src_bytes = sum(p.stat().st_size for p in masters)
    out = sorted(DST.glob("*.webp"))
    dst_bytes = sum(p.stat().st_size for p in out)

    print(f"convertidas agora : {len(stale)}")
    print(f"total no destino  : {len(out)}")
    print(f"masters           : {src_bytes / 1024 / 1024:.1f} MB")
    print(f"distribuição      : {dst_bytes / 1024 / 1024:.1f} MB ({100 * (1 - dst_bytes / src_bytes):.0f}% menor)")
    print(f"média por imagem  : {dst_bytes / len(out) / 1024:.0f} KB")

    orphans = {p.stem for p in out} - {p.stem for p in masters}
    if orphans:
        print(f"\naviso: {len(orphans)} WebP sem PNG correspondente: {sorted(orphans)}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
