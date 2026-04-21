import asyncio
from sqlalchemy import select
from app.core.database import get_session
from app.models.gym import GymModel, GymMembershipModel
from app.models.user import UserModel

async def check_gyms():
    async for session in get_session():
        # Check Gyms
        result = await session.execute(select(GymModel))
        gyms = result.scalars().all()
        print(f"--- Academias ({len(gyms)}) ---")
        for g in gyms:
            print(f"ID: {g.id} | Name: {g.name} | Slug: {g.slug} | Status: {g.status}")
        
        # Check Superusers
        result = await session.execute(select(UserModel).where(UserModel.is_superuser == True))
        supers = result.scalars().all()
        print(f"\n--- Superusuários ({len(supers)}) ---")
        for s in supers:
            print(f"ID: {s.id} | Email: {s.email}")
            
        # Check Memberships
        result = await session.execute(select(GymMembershipModel))
        mems = result.scalars().all()
        print(f"\n--- Matrículas ({len(mems)}) ---")
        for m in mems:
            print(f"User: {m.user_id} | Gym: {m.gym_id} | Role: {m.role} | Active: {m.is_active}")

if __name__ == "__main__":
    asyncio.run(check_gyms())
