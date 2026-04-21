import asyncio
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy import text
import sys
import os

# Adiciona o diretório atual ao sys.path para importar app
sys.path.append(os.getcwd())

from app.core.config import settings

async def main():
    print(f"Connecting to: {settings.database_url}")
    engine = create_async_engine(settings.database_url)
    try:
        async with engine.connect() as conn:
            # Query for templates
            query = text("SELECT id, name, user_id FROM workout_templates LIMIT 10;")
            
            result = await conn.execute(query)
            rows = result.fetchall()
            print("\nWorkout Templates found:")
            for r in rows:
                print(f" - ID: {r[0]}, Name: {r[1]}, UserID: {r[2]}")
            
            # Check alembic version
            try:
                result = await conn.execute(text("SELECT version_num FROM alembic_version;"))
                print(f"\nAlembic version: {result.scalar()}")
            except Exception as e:
                print(f"\nAlembic version table not found or error: {e}")

    except Exception as e:
        print(f"Error connecting to DB: {e}")
    finally:
        await engine.dispose()

if __name__ == "__main__":
    asyncio.run(main())
