import asyncio
import os

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine


async def main():
    db_url = "postgresql+asyncpg://postgres:postgres@localhost:5432/ironlog"
    engine = create_async_engine(db_url)
    async with engine.connect() as conn:
        res = await conn.execute(
            text("""
            SELECT u.email, u.is_superuser, COUNT(gm.gym_id) as gyms
            FROM "users" u
            LEFT JOIN gym_memberships gm ON u.id = gm.user_id
            GROUP BY u.email, u.is_superuser
        """)
        )
        print("USERS IN DB:")
        for row in res.all():
            print(f"- {row.email} (Superuser: {row.is_superuser}, Gyms: {row.gyms})")
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
