#!/usr/bin/env python3
"""Manual trigger for workout templates seed (20 global templates).

Uso:
    cd api
    source venv/bin/activate
    python scripts/seed_workout_templates.py
"""

from __future__ import annotations

import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.seed_workout_templates import seed_workout_templates_catalog


async def seed_templates() -> None:
    print("🌱 Seeding workout_templates catalog...")
    created, updated, skipped = await seed_workout_templates_catalog()
    print(f"✅ Done. created={created} updated={updated} skipped={skipped}")


if __name__ == "__main__":
    asyncio.run(seed_templates())
