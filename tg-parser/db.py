import asyncpg
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

async def save_jobs_batch(jobs, dsn):
    if not jobs:
        return
        
    pool = await asyncpg.create_pool(dsn)
    async with pool.acquire() as conn:
        query = """
        INSERT INTO job_posting_sources (
            source_id, position_name, vacancy_description, company_name_raw,
            source_type, location, contact_social, created_at,
            salary_min, salary_max, salary_currency, is_published, 
            created_by, org_url
        ) VALUES (
            $1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14
        ) ON CONFLICT (source_id) DO UPDATE SET
            org_url = EXCLUDED.org_url,
            created_by = EXCLUDED.created_by;
        """
        
        prepared_data = []
        for j in jobs:
            prepared_data.append((
                j.get('source_id'),           
                j.get('position_name'),        
                j.get('vacancy_description'),   
                j.get('company_name_raw'),      
                j.get('source_type'),
                j.get('location', 'Казахстан'), 
                j.get('contact_social'),        
                j.get('created_at', datetime.now()), 
                j.get('salary_min'),           
                j.get('salary_max'),            
                j.get('salary_currency', 'KZT'),
                j.get('is_published', False),
                j.get('created_by'),
                j.get('org_url') 
            ))

        try:
            await conn.executemany(query, prepared_data)
            logger.info(f"Успешно сохранено/обновлено {len(prepared_data)} вакансий.")
        except Exception as e:
            logger.error(f"Ошибка записи в БД: {e}")
    await pool.close()