import os
import asyncpg

# Эта функция создает соединение с базой, которую мы настроили ранее
async def get_pool():
    return await asyncpg.create_pool(
        dsn=os.getenv("DB_DSN")
    )