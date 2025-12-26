import asyncio
import logging
import hashlib
import re
from telethon import TelegramClient
from config import API_ID, API_HASH, SOURCE_CHANNELS
from filters import is_relevant, extract_contact
from db import save_jobs_batch  

logger = logging.getLogger(__name__)

def clean_text(text):
    if not text: return ""
    text = text.replace("Хэштег", "").replace("Хештег", "")
    cleaned = re.sub(r'[\*⚡️📎🤖\[\]⭐🔥📩📍✉️—–-]', ' ', text)
    return " ".join(cleaned.split()).strip()

def extract_location(text):
    text = text.lower()
    if "алматы" in text or "almaty" in text:
        return "Алматы"
    if "астана" in text or "astana" in text:
        return "Астана"
    if "ташкент" in text or "tashkent" in text:
        return "Ташкент"
    if "шымкент" in text or "shymkent" in text:
        return "Шымкент"
    if "удаленка" in text or "remote" in text or "онлайн" in text:
        return "Remote"
    return "Remote" 

def extract_salary(text):
    pattern = r'(?:от|от\s)?(\d[\d\s]*)(?:\s?[-—то\s]+\s?(\d[\d\s]*))?\s?(?:тенге|тг|₸|руб|usd|\$|€)'
    match = re.search(pattern, text, re.I)
    if match:
        s_min = match.group(1).replace(' ', '') if match.group(1) else None
        s_max = match.group(2).replace(' ', '') if match.group(2) else None
        return s_min, s_max
    return None, None

def extract_company(text):
    if not text:
        return "Не указана"

    known_brands = {
        "Magnum": ["magnum", "магнум", "magnumgo"],
        "Arbuz": ["arbuz", "арбуз"],
        "Halyk Bank": ["halyk", "халык"],
        "Freedom": ["freedom"],
        "Kaspi": ["kaspi", "каспи"],
        "Яндекс": ["yandex", "яндекс", "я.недвиж"]
    }
    
    preview = text[:200].lower()
    for brand_name, variants in known_brands.items():
        for variant in variants:
            if variant in preview:
                return brand_name

    patterns = [
        r'(?m)^([A-ZА-Яa-zа-я0-9\s\.\-]{2,30})(?:\s?\(.*?\))?\s+(?:расширяет|ищет|ищут|в поиске)',
        r'(?:Компания|Работодатель|Company):\s*([A-ZА-Я][a-zA-Zа-яА-Я0-9\s\.\-]+)',
        r'(?:в|во)\s+([A-ZА-Я][a-zA-Zа-яА-Я0-9\s\.\-]{2,25})'
    ]
    
    for pattern in patterns:
        match = re.search(pattern, text, re.I)
        if match:
            res = match.group(1).strip()
            res = re.sub(r'\s(и|в|с|на)$', '', res, flags=re.I)
            if res and len(res.split()) < 5:
                return res
    
    return "Не указана"

async def run_parser():
    client = TelegramClient('ali_parser', API_ID, API_HASH)
    try:
        await client.connect()
        if not await client.is_user_authorized():
            logger.error("Парсер не авторизован!")
            return

        all_jobs = []
        for channel in SOURCE_CHANNELS:
            async for message in client.iter_messages(channel, limit=10):
                if message.text and is_relevant(message.text):
                    raw_text = message.text.strip()
                    
                    s_min, s_max = extract_salary(raw_text)
                    loc = extract_location(raw_text)
                    
                    company_name = extract_company(raw_text)
                    
                    first_line = raw_text.split('\n')[0]
                    position_name = clean_text(first_line)[:255]
                    
                    text_hash = hashlib.md5(raw_text.encode('utf-8')).hexdigest()

                    job = {
                        "source_id": f"{channel}_{message.id}",
                        "position_name": position_name, 
                        "vacancy_description": clean_text(raw_text), 
                        "company_name_raw": company_name, 
                        "source_type": "telegram",
                        "location": loc,  
                        "contact_social": extract_contact(raw_text), 
                        "created_at": message.date.replace(tzinfo=None),
                        "salary_min": s_min,
                        "salary_max": s_max,
                        "salary_currency": "KZT", 
                        "fingerprint": text_hash 
                    }
                    all_jobs.append(job)

        if all_jobs:
            await save_jobs_batch(all_jobs)
            logger.info(f"Processed {len(all_jobs)} jobs. Titles cleaned, Companies found.")
            
    except Exception as e:
        logger.error(f"Parser error: {e}")
    finally:
        await client.disconnect()