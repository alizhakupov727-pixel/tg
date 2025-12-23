# parser.py
import hashlib
import logging
import asyncio
from telethon import TelegramClient, errors
from app.config import API_ID, API_HASH, SOURCE_CHANNELS
from app.filters import extract_contact, is_relevant
from app.db import save_raw_job
from app.services.proxy import get_proxy, report_ban

logger = logging.getLogger(__name__)

def generate_fingerprint(channel_id: int, message_id: int) -> str:
    """Генерация уникального ID согласно ТЗ"""
    raw = f"tg_{channel_id}_{message_id}"
    return hashlib.md5(raw.encode()).hexdigest()

async def process_channel(client, channel_name):
    """Парсинг одного канала"""
    try:
        # Получаем entity канала
        entity = await client.get_entity(channel_name)
        channel_id = entity.id
        
        async for msg in client.iter_messages(entity, limit=50):
            if not msg.text:
                continue

            # 1. Генерация fingerprint (до тяжелой логики)
            fingerprint = generate_fingerprint(channel_id, msg.id)
            
            # TODO: Можно добавить проверку существования в БД здесь, 
            # чтобы не делать extract_contact лишний раз.

            text = msg.text.strip()
            if not is_relevant(text):
                continue

            # Определяем заголовок (например, первая строка сообщения)
            first_line = text.split('\n')[0][:100] # Берем первую строку, макс 100 символов
            
            job = {
                "fingerprint": fingerprint,
                "title": first_line,  # Теперь переменная определена
                "description": text,
                "contact": extract_contact(text),
                "company_name_raw": None,
                "date": msg.date.replace(tzinfo=None) # Важно: убираем часовой пояс для базы
            }
            
            await save_raw_job(job)
            logger.info(f"Saved job from {channel_name}: {msg.id}")

    except Exception as e:
        logger.error(f"Error processing {channel_name}: {e}")
        raise e

async def run_parser():
    proxy_config = await get_proxy()
    
    # Инициализация клиента
    # Session name 'tg-parser-session' сохранит авторизацию
    client = TelegramClient('tg-parser', API_ID, API_HASH, proxy=proxy_config)

    try:
        await client.connect()
        if not await client.is_user_authorized():
            # Внимание: для первого запуска код нужно будет ввести вручную или передать
            # В продакшене сессия должна быть уже сохранена
            logger.error("Client not authorized! Run interactive login first.")
            return

        for channel in SOURCE_CHANNELS:
            logger.info(f"Processing channel: {channel}")
            try:
                await process_channel(client, channel)
            except (errors.RPCError, errors.FloodWaitError) as e:
                # Ошибки API Telegram, возможно бан или лимит
                logger.warning(f"Telegram API Error on {channel}: {e}")
                if proxy_config:
                    await report_ban(proxy_config)
                # Здесь можно добавить логику перезапуска с новым прокси
    
    except Exception as e:
        logger.critical(f"Global parser error: {e}")
    finally:
        await client.disconnect()