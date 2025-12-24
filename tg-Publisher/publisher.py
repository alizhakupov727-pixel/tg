import asyncio
import logging
import os
from aiogram import Bot
from db import get_pool  

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.getenv('BOT_TOKEN')
TARGET_CHANNEL = os.getenv('TARGET_CHANNEL')

if not BOT_TOKEN:
    logger.error("BOT_TOKEN is missing!")
    exit(1)

bot = Bot(token=BOT_TOKEN)

async def publish_jobs():
    pool = await get_pool()
    logger.info('PUBLISHER STARTED: Monitoring database...')

    while True:
        try:
            async with pool.acquire() as conn:
                pending = await conn.fetchval('SELECT count(*) FROM job_posting_sources WHERE is_published = FALSE')
                logger.info(f"STATUS CHECK: Pending: {pending}")

                jobs = await conn.fetch('''
                    SELECT id, title, description, contact 
                    FROM job_posting_sources 
                    WHERE is_published = FALSE 
                    ORDER BY created_at ASC 
                    LIMIT 1
                ''')

                if jobs:
                    for job in jobs:
                        job_id = job['id']
                        title = job['title']
                        desc = job['description'][:3000] if job['description'] else "Без описания"
                        contact = job['contact'] if job['contact'] else ""
                        
                        message_text = f"<b>{title}</b>\n\n{desc}\n\n<b>Контакты:</b> {contact}"

                        try:
                            await bot.send_message(chat_id=TARGET_CHANNEL, text=message_text, parse_mode="HTML")
                            
                            await conn.execute(
                                "UPDATE job_posting_sources SET is_published = TRUE WHERE id = $1", 
                                job_id
                            )
                            logger.info(f"Published job ID: {job_id}")
                            await asyncio.sleep(5)  # Пауза между постами, чтобы не спамить
                        except Exception as e:
                            logger.error(f"Telegram error for job {job_id}: {e}")
                            
                else:
                    logger.info("No new jobs. Waiting...")

        except Exception as e:
            logger.error(f"Database error: {e}")

        await asyncio.sleep(60) 

if __name__ == '__main__':
    asyncio.run(publish_jobs())