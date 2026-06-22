import pandas as pd
from jobspy import scrape_jobs
import psycopg2
from datetime import datetime
import logging
import numpy as np

# Настройки подключения
DB_DSN = "postgresql://parsers:avrhggfxDJWf827D@37.151.89.186:59003/parsers"
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger("DB_Parser")

def save_to_db(data, source_label):
    """Сохранение данных в таблицу job_posting_sources"""
    if data is None or (isinstance(data, pd.DataFrame) and data.empty):
        logger.warning(f"⚠️ {source_label}: Нет данных для записи.")
        return
    
    try:
        conn = psycopg2.connect(DB_DSN)
        cur = conn.cursor()
        
        # Очистка данных от NaN (для корректной работы с SQL NULL)
        data = data.replace({np.nan: None})
        
        count = 0
        for _, row in data.iterrows():
            # Генерируем уникальный ID для базы
            u_id = f"js_{hash(str(row['job_url']))}"
            
            # Подготовка данных
            position = str(row['title'])[:250] if row['title'] else "Unknown Position"
            company = str(row['company'])[:250] if row['company'] else "Unknown Company"
            location = str(row['location'])[:250] if row['location'] else "Remote"
            description = str(row['description'])[:3500] if row['description'] else ""
            
            # Работа с зарплатой (numeric)
            salary_min = row.get('min_amount')
            salary_max = row.get('max_amount')
            currency = str(row.get('currency'))[:10] if row.get('currency') else "USD"

            cur.execute("""
                INSERT INTO job_posting_sources 
                (source_id, position_name, company_name_raw, location, 
                 salary_min, salary_max, salary_currency, 
                 source_type, vacancy_description, created_at, org_url, created_by) 
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) 
                ON CONFLICT (source_id) DO UPDATE SET
                    salary_min = EXCLUDED.salary_min,
                    salary_max = EXCLUDED.salary_max,
                    location = EXCLUDED.location
            """, (u_id, position, company, location, 
                  salary_min, salary_max, currency, 
                  'telegram', description, datetime.now(), row['job_url'], f"jobspy_{row['site']}"))
            count += 1
        
        conn.commit()
        cur.close()
        conn.close()
        logger.info(f"✅ Успешно! Добавлено/обновлено {count} вакансий в job_posting_sources.")
    except Exception as e:
        logger.error(f"❌ Ошибка при записи в БД: {e}")

def run():
    logger.info("🚀 Запуск парсинга (Indeed/Glassdoor)...")
    try:
        # Ищем вакансии Software Engineer
        jobs = scrape_jobs(
            site_name=["indeed", "glassdoor"],
            search_term="Software Engineer",
            location="Remote",
            results_wanted=15, # берем побольше для теста
            country_indeed='usa'
        )
        save_to_db(jobs, "JobSpy")
    except Exception as e:
        logger.error(f"❌ Ошибка парсинга: {e}")

if __name__ == "__main__":
    run()