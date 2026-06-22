import asyncio
import logging
import random
import psycopg2 
from datetime import datetime
from playwright.async_api import async_playwright

# Конфигурация из твоего parser.env
DB_DSN = "postgresql://parsers:avrhggfxDJWf827D@37.151.89.186:59003/parsers"

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger("IndeedHome")

def save_to_remote_db(jobs):
    if not jobs: return
    try:
        conn = psycopg2.connect(DB_DSN)
        cur = conn.cursor()
        for job in jobs:
            # Используем те же поля, что и в твоем db.py
            cur.execute("""
                INSERT INTO job_posting_sources (
                    source_id, position_name, vacancy_description, company_name_raw,
                    source_type, location, created_at, is_published, 
                    created_by, org_url
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (source_id) DO NOTHING
            """, (
                job['source_id'], job['position_name'], job['vacancy_description'],
                job['company_name_raw'], 'telegram', job['location'], 
                datetime.now(), False, 'home_indeed_parser', job['org_url']
            ))
        conn.commit()
        cur.close()
        conn.close()
        logger.info(f"✅ Успешно сохранено в БД: {len(jobs)} вакансий.")
    except Exception as e:
        logger.error(f"❌ Ошибка записи в БД: {e}")

async def parse_indeed(page):
    jobs = []
    try:
        logger.info("Открываю Indeed...")
        await page.goto("https://www.indeed.com/jobs?q=software+developer&l=Remote", timeout=60000)
        
        # Даем время прогрузиться и решить капчу вручную, если появится
        await asyncio.sleep(10) 

        cards = await page.query_selector_all(".job_seen_beacon")
        for card in cards:
            title_elem = await card.query_selector("h2.jobTitle span")
            comp_elem = await card.query_selector("[data-testid='company-name']")
            link_elem = await card.query_selector("h2.jobTitle a")
            
            if title_elem:
                title = await title_elem.inner_text()
                company = await comp_elem.inner_text() if comp_elem else "Indeed Company"
                href = await link_elem.get_attribute("href") if link_elem else ""
                
                jobs.append({
                    "source_id": f"ind_{hash(title + company)}",
                    "position_name": title.strip(),
                    "vacancy_description": f"Вакансия: {title}\nКомпания: {company}\nНайдено через Indeed.",
                    "company_name_raw": company,
                    "location": "Remote",
                    "org_url": f"https://www.indeed.com{href}" if href.startswith("/") else href
                })
        return jobs
    except Exception as e:
        logger.error(f"Ошибка парсинга: {e}")
        return []

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context()
        page = await context.new_page()

        found = await parse_indeed(page)
        if found:
            save_to_remote_db(found)
            logger.info("Данные в базе. Паблишер должен их подхватить.")
        
        await asyncio.sleep(5)
        await browser.close()

if __name__ == "__main__":
    asyncio.run(main())