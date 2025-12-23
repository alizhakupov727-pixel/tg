import asyncio
import os
import asyncpg

async def run():
    # Скрипт возьмет DB_DSN из окружения контейнера
    dsn = os.getenv('DB_DSN')
    try:
        conn = await asyncpg.connect(dsn)
        print("Подключение к удаленной базе успешно!")
        await conn.execute('''
            CREATE TABLE IF NOT EXISTS job_posting_sources (
                id SERIAL PRIMARY KEY,
                fingerprint_source VARCHAR(255) UNIQUE,
                title TEXT,
                description TEXT,
                contact JSONB,
                company_name_raw TEXT,
                source_type TEXT,
                is_published BOOLEAN DEFAULT FALSE,
                created_at TIMESTAMP DEFAULT NOW()
            );
        ''')
        print("Таблица 'job_posting_sources' создана или уже существует.")
        await conn.close()
    except Exception as e:
        print(f"Ошибка: {e}")

if __name__ == '__main__':
    asyncio.run(run())