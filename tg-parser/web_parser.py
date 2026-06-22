import pandas as pd
from jobspy import scrape_jobs
import psycopg2
from datetime import datetime
import logging
import numpy as np
import asyncio
import hashlib

DB_DSN = "postgresql://parsers:avrhggfxDJWf827D@37.151.89.186:59003/parsers"

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger("Web_Parser")

def generate_stable_id(url):
    """Генерирует уникальный ID на основе URL, чтобы не было дублей."""
    if not url:
        return None
    return f"js_{hashlib.md5(str(url).encode('utf-8')).hexdigest()}"

def save_to_db(data):
    if data is None or (isinstance(data, pd.DataFrame) and data.empty):
        return

    conn = None
    try:
        conn = psycopg2.connect(DB_DSN)
        
        conn.autocommit = True 
        cur = conn.cursor()
        
        data = data.replace({np.nan: None})
        
        saved_count = 0
        for _, row in data.iterrows():
            u_id = generate_stable_id(row.get('job_url'))
            if not u_id: continue

            try:
                cur.execute("""
                    INSERT INTO job_posting_sources 
                    (source_id, position_name, company_name_raw, location, 
                     salary_min, salary_max, salary_currency, 
                     source_type, vacancy_description, created_at, org_url, created_by) 
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) 
                    ON CONFLICT (source_id) DO NOTHING
                """, (
                    u_id,
                    str(row.get('title', ''))[:250],
                    str(row.get('company', ''))[:250],
                    str(row.get('location', ''))[:250],
                    row.get('min_amount'),
                    row.get('max_amount'),
                    str(row.get('currency', ''))[:10] if row.get('currency') else None,
                    'telegram',  
                    str(row.get('description', ''))[:3500],
                    datetime.now(),
                    row.get('job_url'),
                    f"jobspy_{row.get('site', 'unknown')}"
                ))
                
                if cur.rowcount > 0:
                    saved_count += 1
            except Exception as row_error:
              
                logger.warning(f"⚠️ Пропущена вакансия {u_id}: {row_error}")

        cur.close()
        logger.info(f"✅ Обработка завершена. Новых вакансий из веба добавлено: {saved_count}")
        
    except Exception as e:
        logger.error(f"❌ Ошибка подключения к БД: {e}")
    finally:
        if conn:
            conn.close()

async def run_web_parsers():
    search_queries = ["Software Engineer", "Frontend Developer", "Backend Developer", "Data Scientist"]
    
    
    direct_sites = ["indeed", "glassdoor", "google"]
    
    logger.info(f"🌐 Запуск парсинга. Источники: Indeed, Glassdoor + Google (для CareerBuilder/EuroJobs)")
    
    loop = asyncio.get_event_loop()
    all_jobs_list = []

    for query in search_queries:
        logger.info(f"🔎 Поиск '{query}'...")
        
        try:
            jobs = await loop.run_in_executor(None, lambda: scrape_jobs(
                site_name=direct_sites, 
                search_term=query,
                location="Remote",  
                results_wanted=50,  
                hours_old=24,
                country_indeed='USA' 
            ))
            
            if not jobs.empty:
                
                cb_count = jobs['job_url'].str.contains('careerbuilder', case=False).sum()
                ej_count = jobs['job_url'].str.contains('eurojobs', case=False).sum()
                
                logger.info(f"   Найдено {len(jobs)} вакансий. (Из них CareerBuilder: {cb_count}, EuroJobs: {ej_count})")
                all_jobs_list.append(jobs)
            else:
                logger.info(f"   Вакансий по запросу '{query}' не найдено.")
                
        except Exception as e:
            logger.error(f"⚠️ Ошибка при поиске '{query}': {e}")
            await asyncio.sleep(2)

    if all_jobs_list:
        logger.info("💾 Объединение данных и сохранение в БД...")
        final_df = pd.concat(all_jobs_list, ignore_index=True)
        final_df.drop_duplicates(subset=['job_url'], inplace=True)
        save_to_db(final_df)
    else:
        logger.warning("⚠️ За текущий цикл ничего не найдено.")

if __name__ == "__main__":
    asyncio.run(run_web_parsers())
