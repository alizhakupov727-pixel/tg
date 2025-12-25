import os
import asyncpg
import json
import logging

logger = logging.getLogger(__name__)
_pool = None 

async def get_pool() -> asyncpg.Pool:
    global _pool
    if _pool is None:
        dsn = os.getenv("DB_DSN", "postgresql://parsers:avrhggfxDJWf827D@37.151.89.186:59003/parsers")
        _pool = await asyncpg.create_pool(dsn=dsn, min_size=1, max_size=5)
    return _pool

async def save_jobs_batch(jobs: list):
    if not jobs:
        return
    pool = await get_pool()

    query = """
        INSERT INTO job_posting_sources
        (fingerprint_source, title, description, contact, company_name_raw, source_type, created_at, is_published)
        VALUES ($1, $2, $3, $4, $5, 'telegram', $6::timestamp, 
                CASE WHEN $6::timestamp < NOW() - INTERVAL '24 hours' THEN TRUE ELSE FALSE END)
        ON CONFLICT (fingerprint_source) DO NOTHING
    """
    
    async with pool.acquire() as conn:
        values = []
        for j in jobs:
            raw_date = j.get("date")
            clean_date = raw_date.replace(tzinfo=None) if raw_date else None
            
            values.append((
                j["fingerprint"], 
                j["title"], 
                j["description"], 
                json.dumps(j.get("contact", {})), 
                j.get("company_name_raw", ""), 
                clean_date
            ))
        
        try:
            await conn.executemany(query, values)
            logger.info(f"DB Success: Saved {len(values)} jobs")
        except Exception as e:
            logger.error(f"DB Error during batch insert: {e}")