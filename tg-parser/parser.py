import hashlib
import logging
import asyncio
from telethon import TelegramClient, errors
from config import API_ID, API_HASH, SOURCE_CHANNELS
from filters import extract_contact, is_relevant
from db import save_raw_job
from services.proxy import get_proxy, report_ban
logger = logging.getLogger(__name__)

def generate_fingerprint(channel_id: int, message_id: int) -> str:
    """Генерация уникального ID согласно ТЗ"""
    raw = f"tg_{channel_id}_{message_id}"
    return hashlib.md5(raw.encode()).hexdigest()

async def process_channel(client, channel_name):
    """Парсинг одного канала"""
    try:
        entity = await client.get_entity(channel_name)
        channel_id = entity.id
        
        async for msg in client.iter_messages(entity, limit=50):
            if not msg.text:
                continue

            fingerprint = generate_fingerprint(channel_id, msg.id)
            text = msg.text.strip()
            
            if not is_relevant(text):
                continue

            first_line = text.split('\n')[0][:100] 
            
            job = {
                "fingerprint": fingerprint,
                "title": first_line,
                "description": text,
                "contact": extract_contact(text),
                "company_name_raw": None,
                "date": msg.date.replace(tzinfo=None)
            }
            
            await save_raw_job(job)
            logger.info(f"Saved job from {channel_name}: {msg.id}")

    except Exception as e:
        logger.error(f"Error processing {channel_name}: {e}")
       

async def run_parser():
    proxy_config = None
    try:
        proxy_config = await get_proxy()
    except Exception as e:
        logger.warning(f"Could not get proxy, trying direct connection: {e}")

    client = TelegramClient('ali_parser', API_ID, API_HASH, proxy=proxy_config)

    try:
        await client.connect()
        if not await client.is_user_authorized():
            logger.error("Client not authorized! Run interactive login first.")
            return

        for channel in SOURCE_CHANNELS:
            logger.info(f"Processing channel: {channel}")
            try:
                await process_channel(client, channel)
            except (errors.RPCError, errors.FloodWaitError) as e:
                logger.warning(f"Telegram API Error on {channel}: {e}")
                if proxy_config:
                    await report_ban(proxy_config)
    
    except Exception as e:
        logger.critical(f"Global parser error: {e}")
    finally:
        if 'client' in locals() and client.is_connected():
            await client.disconnect()