import os
import asyncio
import httpx
from app.core.auth import create_access_token
from app.core.config import settings
from app.core.database import get_session
from sqlalchemy import select
from app.models.user import UserModel

async def debug_management():
    async for session in get_session():
        result = await session.execute(
            select(UserModel).where(UserModel.email == os.environ.get("SEED_DASHBOARD_ADMIN_EMAIL", "admin@ironlog.local"))
        )
        user = result.scalar_one_or_none()
        if not user:
            print("User not found")
            return
            
        token = create_access_token(data={"sub": str(user.id)})
        print(f"Token generated for {user.email}")
        
        headers = {
            "Authorization": f"Bearer {token}",
            "X-Gym-Id": "gym_seed_ironlog-hq"
        }
        
        async with httpx.AsyncClient() as client:
            # Test Gym List
            resp = await client.get("http://localhost:9500/api/v1/management/gyms", headers=headers)
            print(f"Gyms List: {resp.status_code} | {resp.text}")
            
            # Test Overview
            resp = await client.get("http://localhost:9501/api/v1/management/overview", headers=headers)
            print(f"Overview (9501): {resp.status_code} | {resp.text}")
            
            # Test Members
            resp = await client.get("http://localhost:9501/api/v1/management/gyms/gym_seed_ironlog-hq/members", headers=headers)
            print(f"Members (9501): {resp.status_code} | {resp.text}")

if __name__ == "__main__":
    asyncio.run(debug_management())
