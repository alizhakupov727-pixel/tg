import asyncio
import logging
import os
from aiogram import Bot
from db import get_pool

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.getenv('BOT_TOKEN')
TARGET_CHANNEL = os.getenv('TARGET_CHANNEL')

bot = Bot(token=BOT_TOKEN)

async def publish_jobs():
    pool = await get_pool()
    logger.info('PUBLISHER STARTED: Monitoring database...')

    while True:
        try:
            async with pool.acquire() as conn:
                pending = await conn.fetchval('SELECT count(*) FROM job_posting_sources WHERE is_published = FALSE')
                published = await conn.fetchval('SELECT count(*) FROM job_posting_sources WHERE is_published = TRUE')
                logger.info(f"STATUS CHECK: Pending: {pending} | Published: {published}")

                jobs = await conn.fetch('''
                    SELECT id, title, description 
                    FROM job_posting_sources 
                    WHERE is_published = FALSE 
                    ORDER BY created_at ASC 
                    LIMIT 5
                ''')

                if jobs:
                    for job in jobs:
                        job_id = job['id']
                        title = job['title']
                        desc = job['description'][:3500] if job['description'] else ""
                        message_text = f"<b>{title}</b>\n\n{desc}"

                        try:
                            await bot.send_message(chat_id=TARGET_CHANNEL, text=message_text, parse_mode="HTML")
                            
                            await conn.execute(
                                "UPDATE job_posting_sources SET is_published = TRUE WHERE id = $1", 
                                job_id
                            )
                            logger.info(f"Done: {title[:40]}...")
                            await asyncio.sleep(5) 
                        except Exception as e:
                            logger.error(f"Telegram error for job {job_id}: {e}")
                else:
                    logger.info("Queue empty. Waiting for new jobs from parser...")

        except Exception as e:
            logger.error(f"Database error: {e}")

        await asyncio.sleep(60)



if __name__ == '__main__':
    asyncio.run(publish_jobs())