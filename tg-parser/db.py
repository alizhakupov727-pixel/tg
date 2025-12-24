import asyncpg
import os
import json
import logging

logger = logging.getLogger(__name__)
_pool: asyncpg.Pool | None = None

async def get_pool() -> asyncpg.Pool:
    global _pool
    if _pool is None:
        _pool = await asyncpg.create_pool(
            dsn=os.getenv("DB_DSN"),
            min_size=1,
            max_size=5,
        )
    return _pool

async def save_raw_job(job: dict):
    pool = await get_pool()
    query = """
        INSERT INTO job_posting_sources
        (fingerprint_source, title, description, contact, company_name_raw, source_type, created_at)
        VALUES ($1, $2, $3, $4, $5, 'telegram', $6)
        ON CONFLICT (fingerprint_source) DO NOTHING
    """
    async with pool.acquire() as conn:
        await conn.execute(
            query,
            job["fingerprint"],
            job["title"],
            job["description"],
            json.dumps(job["contact"]),
            job["company_name_raw"],
            job["date"]
        )

async def save_jobs_batch(jobs: list):
    pool = await get_pool()
    query = """
        INSERT INTO job_posting_sources
        (fingerprint_source, title, description, contact, company_name_raw, source_type, created_at)
        VALUES ($1, $2, $3, $4, $5, 'telegram', $6)
        ON CONFLICT (fingerprint_source) DO NOTHING
    """
    async with pool.acquire() as conn:
        values = [
            (j["fingerprint"], j["title"], j["description"], 
             json.dumps(j["contact"]), j["company_name_raw"], j["date"])
            for j in jobs
        ]
        await conn.executemany(query, values)