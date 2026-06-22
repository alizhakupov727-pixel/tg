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
    """Очистка текста для HTML Telegram."""
    if not text: return ""
    text = re.sub(r'<[^>]+>', '', text) 
    return text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

def smart_format(text):
    """Превращает слипшийся текст в красивую структуру с заголовками."""
    if not text: return ""
    
    if len(text) > 3500:
        text = text[:3500] + "...\n\n[Текст сокращен из-за лимитов Telegram]"

    headers = [
        "Вакансия:", "Компания:", "Город:", "Формат:", "График:", "Оклад:",
        "Обязанности:", "Требования:", "Условия:", "Задачи:", "Стек:", 
        "Будет плюсом:", "Мы предлагаем:", "Кого мы ищем:", "Кратко о роли:",
        "Требования (обязательно):", "Софт скиллы:", "Для отклика:"
    ]
    
    formatted = text
    for h in headers:
        pattern = re.compile(re.escape(h), re.IGNORECASE)
        formatted = pattern.sub(f"\n<b>{h.upper()}</b>", formatted)
    
    formatted = re.sub(r'(?m)^[-—•]\s*', '• ', formatted)
    formatted = re.sub(r'\n{3,}', '\n\n', formatted)
    
    return formatted.strip()

async def publish_jobs(): 
    logger.info("🚀 ПАБЛИШЕР ЗАПУЩЕН")
    pool = await get_pool()
    
    while True:
        try:
            async with pool.acquire() as conn:
                row = await conn.fetchrow("""
                    SELECT id, position_name, vacancy_description, company_name_raw,
                           contact_social, salary_min, salary_max, salary_currency, location
                    FROM job_posting_sources
                    WHERE is_published = FALSE 
                    ORDER BY id ASC LIMIT 1
                """)

                if row:
                    raw_pos = row['position_name'] or "ВАКАНСИЯ"
                    company = row['company_name_raw'] or ""
                    title_block = f"💼 <b>{raw_pos.upper()}</b>"
                    if company and company != "Не указана":
                        title_block += f" в <b>{company}</b>"

                    salary_block = ""
                    if row['salary_min'] or row['salary_max']:
                        s_min = f"{int(row['salary_min']):,}".replace(',', ' ') if row['salary_min'] else "..."
                        s_max = f"{int(row['salary_max']):,}".replace(',', ' ') if row['salary_max'] else "..."
                        curr = row['salary_currency'] or "₸"
                        salary_block = f"💰 <b>ЗП:</b> {s_min} - {s_max} {curr}\n"

                    loc_block = ""
                    if row['location'] and row['location'].lower() != "remote":
                        loc_block = f"📍 <b>Локация:</b> {row['location']}\n"
                    elif row['location'] and row['location'].lower() == "remote":
                        loc_block = f"🏠 <b>Формат:</b> Удаленка\n"

                    description = smart_format(clean_html(row['vacancy_description']))

                    final_message = (
                        f"{title_block}\n\n"
                        f"{salary_block}"
                        f"{loc_block}"
                        f"──────────────────\n\n"
                        f"{description}\n\n"
                        f"──────────────────\n"
                        f"✉️ <b>Контакт:</b> {row['contact_social'] or 'в тексте'}\n\n"
                        f"🤖 #вакансия #job #kazakhstan"
                    )

                    try:
                        await bot.send_message(TARGET_CHANNEL, final_message, parse_mode="HTML")
                        logger.info(f"✅ Готово (ID {row['id']}): {raw_pos}")
                    except Exception as e:
                        logger.error(f"❌ Ошибка отправки ID {row['id']}: {e}")
                        
                        if "can't parse" in str(e).lower():
                            await bot.send_message(TARGET_CHANNEL, final_message, parse_mode=None)
                        elif "too long" in str(e).lower():
                            logger.warning(f"⚠️ Вакансия ID {row['id']} пропущена — слишком длинная.")
                    
                    await conn.execute("UPDATE job_posting_sources SET is_published = TRUE WHERE id = $1", row['id'])
                    
                    await asyncio.sleep(10) 
                else:
                    await asyncio.sleep(60) 

        except Exception as e:
            logger.error(f"🔥 Ошибка цикла: {e}")
            await asyncio.sleep(10)

if __name__ == '__main__':
    asyncio.run(publish_jobs())