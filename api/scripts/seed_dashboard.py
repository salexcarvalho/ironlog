#!/usr/bin/env python3
"""Seed script: cria usuário, gym, permissions e dados de teste.

Uso:
    cd api
    source venv/bin/activate
    python scripts/seed_dashboard.py

Ou via Docker:
    docker compose exec api python scripts/seed_dashboard.py
"""

import asyncio
import uuid
from datetime import datetime

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import select, func

from app.core.database import async_session_factory
from app.core.seed_permissions import DEFAULT_PERMISSIONS
from app.models.gym import GymModel, GymMembershipModel, PermissionModel
from app.models.user import UserModel
from app.services.auth_service import hash_password


# ── Configuração de Teste ──

SEED_USERS = [
    {
        "name": "Admin Owner",
        "email": "admin@test.com",
        "password": "Admin1234!",
        "role": "owner",
    },
    {
        "name": "Manager Test",
        "email": "manager@test.com",
        "password": "Manager1234!",
        "role": "manager",
    },
    {
        "name": "Professional Test",
        "email": "pro@test.com",
        "password": "Pro1234!",
        "role": "professional",
    },
]

SEED_GYMS = [
    {"name": "Iron Gym Central", "slug": "iron-gym-central"},
    {"name": "FitBox Studio", "slug": "fitbox-studio"},
]


async def seed():
    """Run all seed operations."""
    print("🌱 Starting dashboard seed...")

    async with async_session_factory() as session:
        # 1. Seed permissions — always check count, not just existence
        count_result = await session.execute(select(func.count()).select_from(PermissionModel))
        perm_count = count_result.scalar() or 0
        if perm_count < len(DEFAULT_PERMISSIONS):
            print(f"  📋 Seeding permissions (found {perm_count}, need {len(DEFAULT_PERMISSIONS)})...")
            for role, resource, action in DEFAULT_PERMISSIONS:
                session.add(PermissionModel(
                    id=f"perm_{role}_{resource}_{action}",
                    role=role,
                    resource=resource,
                    action=action,
                ))
            await session.commit()
            print(f"    ✅ {len(DEFAULT_PERMISSIONS)} permissions created")
        else:
            print(f"  📋 Permissions already exist ({perm_count}) — skipping")

        # 2. Create gyms
        print("  🏋️ Creating gyms...")
        created_gyms = {}
        for gym_data in SEED_GYMS:
            existing = await session.execute(
                select(GymModel).where(GymModel.slug == gym_data["slug"])
            )
            if existing.scalar_one_or_none():
                print(f"    ⏭️  Gym '{gym_data['slug']}' already exists")
                continue

            gym = GymModel(
                id=f"gym_{uuid.uuid4().hex[:12]}",
                name=gym_data["name"],
                slug=gym_data["slug"],
            )
            session.add(gym)
            created_gyms[gym_data["slug"]] = gym
            print(f"    ✅ Gym '{gym.name}' created (id: {gym.id})")

        # 3. Create users and memberships
        print("  👤 Creating users...")

        for i, user_data in enumerate(SEED_USERS):
            existing = await session.execute(
                select(UserModel).where(UserModel.email == user_data["email"])
            )
            if existing.scalar_one_or_none():
                print(f"    ⏭️  User '{user_data['email']}' already exists")
                continue

            user = UserModel(
                id=f"usr_{uuid.uuid4().hex[:12]}",
                name=user_data["name"],
                email=user_data["email"],
                password_hash=hash_password(user_data["password"]),
            )
            session.add(user)
            # Flush to persist user before creating memberships (FK constraint)
            await session.flush()
            print(f"    ✅ User '{user.name}' created ({user_data['role']})")

            # Assign to first gym
            first_gym = created_gyms.get(SEED_GYMS[0]["slug"])
            if first_gym:
                membership = GymMembershipModel(
                    id=f"gm_{uuid.uuid4().hex[:12]}",
                    user_id=user.id,
                    gym_id=first_gym.id,
                    role=user_data["role"],
                )
                session.add(membership)
                print(f"      → Membership: {user_data['role']} in '{first_gym.name}'")

            # Assign manager to second gym too
            if user_data["role"] == "manager" and len(SEED_GYMS) > 1:
                second_gym = created_gyms.get(SEED_GYMS[1]["slug"])
                if second_gym:
                    membership2 = GymMembershipModel(
                        id=f"gm_{uuid.uuid4().hex[:12]}",
                        user_id=user.id,
                        gym_id=second_gym.id,
                        role="manager",
                    )
                    session.add(membership2)
                    print(f"      → Membership: manager in '{second_gym.name}'")

        await session.commit()

    print("\n✅ Seed completed successfully!")
    print("\n📝 Credenciais de teste:")
    for u in SEED_USERS:
        print(f"   {u['name']:20s} | {u['email']:20s} | {u['password']}")
    print(f"\n🔗 Dashboard: http://localhost:3000")
    print(f"🔗 API:        http://localhost:9500")
    print(f"🔗 Swagger:    http://localhost:9500/api/v1/docs")


if __name__ == "__main__":
    asyncio.run(seed())
