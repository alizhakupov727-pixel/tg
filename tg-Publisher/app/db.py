import os
import asyncpg

async def get_pool():
    return await asyncpg.create_pool(
        dsn=os.getenv("DB_DSN")
    )