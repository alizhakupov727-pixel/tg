import asyncio
import logging
import os
from aiogram import Bot
from db import get_pool

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Загрузка переменных окружения
BOT_TOKEN = os.getenv("BOT_TOKEN")
TARGET_CHANNEL = os.getenv("TARGET_CHANNEL")

bot = Bot(token=BOT_TOKEN)

async def publish_jobs():
    pool = await get_pool()
    logger.info("Publisher started and waiting for new jobs...")
    
    while True:
        try:
            async with pool.acquire() as conn:
                # ВАЖНО: Фильтруем только те, что созданы в последние 10 минут
                # Это исключает отправку старого архива из истории каналов
                jobs = await conn.fetch("""
                    SELECT id, title, description 
                    FROM job_posting_sources 
                    WHERE is_published = FALSE 
                    AND created_at > NOW() - INTERVAL '10 minutes'
                    ORDER BY created_at ASC 
                    LIMIT 5
                """)
                
                if not jobs:
                    # Если новых вакансий нет, просто пропускаем итерацию
                    pass
                else:
                    for job in jobs:
                        # Формируем текст (ограничение 4096 символов для Telegram)
                        message_text = f"<b>{job['title']}</b>\n\n{job['description'][:3500]}"
                        
                        try:
                            await bot.send_message(
                                chat_id=TARGET_CHANNEL, 
                                text=message_text, 
                                parse_mode="HTML"
                            )
                            
                            # Помечаем как опубликованное, чтобы не дублировать
                            await conn.execute(
                                "UPDATE job_posting_sources SET is_published = TRUE WHERE id = $1", 
                                job['id']
                            )
                            logger.info(f"Published job: {job['title']}")
                            
                            # Небольшая пауза между сообщениями (защита от спам-фильтра)
                            await asyncio.sleep(3) 
                        except Exception as e:
                            logger.error(f"Error sending to Telegram: {e}")

        except Exception as e:
            logger.error(f"Publisher error: {e}")
        
        # Проверяем базу каждую минуту (60 сек вместо 300), чтобы вакансии были "свежими"
        await asyncio.sleep(60)

if __name__ == "__main__":
    asyncio.run(publish_jobs())