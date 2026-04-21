import asyncio
import os
import sys

from sqlalchemy import select
from app.core.database import async_session_factory
from app.models.user import UserModel
from app.core.logger import logger

async def main():
    if len(sys.argv) < 2:
        print("Usage: python -m app.scripts.grant_superadmin <email>")
        sys.exit(1)

    email = sys.argv[1].strip()

    async with async_session_factory() as session:
        result = await session.execute(
            select(UserModel).where(UserModel.email == email)
        )
        user = result.scalar_one_or_none()

        if not user:
            print(f"Error: User with email {email} not found.")
            sys.exit(1)

        user.is_superuser = True
        await session.commit()
        print(f"Success: User {email} is now a superuser.")

if __name__ == "__main__":
    asyncio.run(main())
