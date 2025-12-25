import asyncio
import logging
import os
import re  
from aiogram import Bot
from db import get_pool  

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.getenv('BOT_TOKEN')
TARGET_CHANNEL = os.getenv('TARGET_CHANNEL')

bot = Bot(token=BOT_TOKEN)

def clean_html(text):
    if not text:
        return ""
    text = re.sub(r'<[^>]+>', '', text)
    return text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

async def publish_jobs(): 
    pool = await get_pool()
    logger.info("PUBLISHER STARTED: Monitoring database...")
    
    while True:
        try:
            async with pool.acquire() as conn:
                row = await conn.fetchrow("""
                    SELECT id, position_name, vacancy_description, 
                           salary_min, salary_max, salary_currency, 
                           location, contact_social
                    FROM job_posting_sources 
                    WHERE is_published = FALSE 
                    ORDER BY id ASC 
                    LIMIT 1
                """)

                if row:
                    raw_pos = row['position_name']
                    if not raw_pos or raw_pos.strip() == "":
                        raw_pos = row['vacancy_description'].split('\n')[0][:100]
                    pos_name = clean_html(raw_pos).upper()
                    
                    salary_info = ""
                    if row['salary_min'] or row['salary_max']:
                        s_min = f"{int(row['salary_min']):,}".replace(',', ' ') if row['salary_min'] else "..."
                        s_max = f"{int(row['salary_max']):,}".replace(',', ' ') if row['salary_max'] else "..."
                        
                        curr = row['salary_currency'] or "₸"
                        if curr in ["KZT", "тенге", "₸"]: curr = "₸"
                        elif curr == "USD": curr = "$"
                        
                        salary_info = f"💰 <b>ЗП:</b> {s_min} - {s_max} {curr}\n"

                    location_info = ""
                    loc = row['location']
                    if loc and loc.lower() not in ['не указана', 'none', '']:
                        if "remote" in loc.lower() or "удаленка" in loc.lower():
                            location_info = "🏠 <b>Формат:</b> Удаленка (Remote)\n"
                        else:
                            location_info = f"📍 <b>Локация:</b> {loc}\n"
                    
                    description = clean_html(row['vacancy_description'])
                    if len(description) > 3000:
                        description = description[:3000] + "..."

                    message = (
                        f"💼 <b>{pos_name}</b>\n"
                        f"{salary_info}"
                        f"{location_info}"
                        f"──────────────────\n\n"
                        f"{description}\n\n"
                        f"✉️ <b>Контакт:</b> {row['contact_social'] or 'в тексте'}\n\n"
                        f"🤖 #вакансия #job #kazakhstan"
                    )

                    try:
                        await bot.send_message(TARGET_CHANNEL, message, parse_mode="HTML")
                        await conn.execute("UPDATE job_posting_sources SET is_published = TRUE WHERE id = $1", row['id'])
                        logger.info(f"Published job ID: {row['id']}")
                    except Exception as send_err:
                        logger.error(f"Send error: {send_err}")
                        await bot.send_message(TARGET_CHANNEL, message, parse_mode=None)
                        await conn.execute("UPDATE job_posting_sources SET is_published = TRUE WHERE id = $1", row['id'])

                    await asyncio.sleep(10) 
                else:
                    await asyncio.sleep(60) 
                    
        except Exception as e:
            logger.error(f"Loop Error: {e}")
            await asyncio.sleep(10)

if __name__ == '__main__':
    asyncio.run(publish_jobs())