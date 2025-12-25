import os
import asyncpg
import logging
from datetime import datetime

logger = logging.getLogger(__name__)
_pool = None 

async def get_pool() -> asyncpg.Pool:
    global _pool
    if _pool is None:
        dsn = os.getenv("DB_DSN", "postgresql://parsers:avrhggfxDJWf827D@37.151.89.186:59003/parsers")
        try:
            _pool = await asyncpg.create_pool(dsn=dsn, min_size=1, max_size=5)
            logger.info("Database pool created successfully.")
        except Exception as e:
            logger.error(f"Failed to create database pool: {e}")
            raise e
    return _pool

async def save_jobs_batch(jobs):
    if not jobs:
        return

    pool = await get_pool()
    async with pool.acquire() as conn:
        data = []
        for j in jobs:
            data.append((
                j.get('source_id'),
                j.get('position_name'),
                j.get('vacancy_description'),
                j.get('company_name_raw'),
                j.get('source_type'),
                j.get('location'),
                j.get('contact_social'),
                float(j['salary_min']) if j.get('salary_min') else None,
                float(j['salary_max']) if j.get('salary_max') else None,
                j.get('salary_currency'),
                j.get('created_at')
            ))
        
        try:
            await conn.executemany("""
                INSERT INTO job_posting_sources (
                    source_id, position_name, vacancy_description, 
                    company_name_raw, source_type, location, 
                    contact_social, salary_min, salary_max, 
                    salary_currency, created_at
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
                ON CONFLICT (source_id) DO NOTHING
            """, data)
            logger.info(f"Successfully saved {len(data)} jobs to database.")
        except Exception as e:
            logger.error(f"Database error during batch insert: {e}")