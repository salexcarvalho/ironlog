import asyncio
from sqlalchemy import select, update
from app.core.database import async_session_factory
from app.models.workout import WorkoutTemplateModel
from app.models.exercise import ExerciseModel
from app.models.social import CommunityTemplateModel
from app.models.user import UserModel
from app.core.config import settings

async def main():
    email = settings.seed_dashboard_admin_email
    print(f"Converting legacy data for {email} to GLOBAL mode...")

    async with async_session_factory() as session:
        # 1. Get User ID
        res = await session.execute(select(UserModel).where(UserModel.email == email))
        user = res.scalar_one_or_none()
        
        if not user:
            print(f"User {email} not found. Skipping targeted conversion.")
            return

        user_id = user.id
        print(f"Found User ID: {user_id}")

        # 2. Convert Exercises
        # Targeting only those owned by this user or this gym context
        ex_result = await session.execute(
            update(ExerciseModel)
            .where(ExerciseModel.user_id == user_id)
            .values(user_id=None, gym_id=None)
        )
        exercises_updated = ex_result.rowcount

        # 3. Convert Workout Templates (Sync table)
        wt_result = await session.execute(
            update(WorkoutTemplateModel)
            .where(WorkoutTemplateModel.user_id == user_id)
            .values(user_id=None)
        )
        templates_updated = wt_result.rowcount

        # 4. Convert Community Templates (Marketplace)
        ct_result = await session.execute(
            update(CommunityTemplateModel)
            .where(CommunityTemplateModel.author_user_id == user_id)
            .values(gym_id=None, source='global')
        )
        community_updated = ct_result.rowcount

        await session.commit()
        
        print(f"Success!")
        print(f"- {exercises_updated} Exercises converted.")
        print(f"- {templates_updated} Workout Templates converted.")
        print(f"- {community_updated} Community Templates converted.")

if __name__ == "__main__":
    asyncio.run(main())
