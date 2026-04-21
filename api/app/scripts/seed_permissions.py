"""Seed default RBAC permissions.

Usage:
  python -m app.scripts.seed_permissions
"""

from __future__ import annotations

from sqlalchemy import create_engine, select
from sqlmodel import Session

from app.core.config import settings
from app.core.seed_permissions import DEFAULT_PERMISSIONS
from app.models.gym import PermissionModel


def _permission_id(role: str, resource: str, action: str) -> str:
    return f"perm_{role}_{resource}_{action}".replace("-", "_")


def run_seed() -> tuple[int, int]:
    """Insert missing permissions from DEFAULT_PERMISSIONS.

    Returns:
        (inserted_count, skipped_count)
    """
    engine = create_engine(settings.database_url_sync)

    inserted = 0
    skipped = 0
    with Session(engine) as session:
        existing = session.exec(select(PermissionModel)).scalars().all()
        existing_keys = {(p.role, p.resource, p.action) for p in existing}

        for role, resource, action in DEFAULT_PERMISSIONS:
            key = (role, resource, action)
            if key in existing_keys:
                skipped += 1
                continue

            session.add(
                PermissionModel(
                    id=_permission_id(role, resource, action),
                    role=role,
                    resource=resource,
                    action=action,
                )
            )
            existing_keys.add(key)
            inserted += 1

        session.commit()

    return inserted, skipped


def main() -> None:
    inserted, skipped = run_seed()
    total = len(DEFAULT_PERMISSIONS)
    print(
        "permissions seed complete",
        f"inserted={inserted}",
        f"skipped={skipped}",
        f"catalog_total={total}",
    )


if __name__ == "__main__":
    main()
