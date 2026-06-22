import asyncio
import logging
import hashlib
import re
import socks   
from telethon import TelegramClient
from config import API_ID, API_HASH, SOURCE_CHANNELS, DB_DSN
from filters import is_relevant, extract_contact
from db import save_jobs_batch 
from services.proxy import get_proxy, report_ban  

logger = logging.getLogger(__name__)

def clean_text(text):
    if not text: return ""
    text = text.replace("Хэштег", "").replace("Хештег", "")
    cleaned = re.sub(r'[\*⚡️📎🤖\[\]⭐🔥📩📍✉️—–-]', ' ', text)
    return " ".join(cleaned.split()).strip()

def extract_location(text):
    text = text.lower()
    cities = {
        "Алматы": ["алматы", "almaty"],
        "Астана": ["астана", "astana"],
        "Ташкент": ["ташкент", "tashkent"],
        "Шымкент": ["шымкент", "shymkent"]
    }
    for city, variants in cities.items():
        if any(v in text for v in variants):
            return city
    if any(v in text for v in ["удаленка", "remote", "онлайн"]):
        return "Remote"
    return "Remote" 

def extract_company(text):
    if not text: return "Не указана"
    known_brands = {
        "Magnum": ["magnum", "магнум", "magnumgo"],
        "Arbuz": ["arbuz", "арбуз"],
        "Halyk Bank": ["halyk", "халык"],
        "Freedom": ["freedom"],
        "Kaspi": ["kaspi", "каспи"],
        "Яндекс": ["yandex", "яндекс"]
    }
    preview = text[:200].lower()
    for brand, variants in known_brands.items():
        if any(v in preview for v in variants): return brand
    
    patterns = [
        r'(?m)^([A-ZА-Яa-zа-я0-9\s\.\-]{2,30})(?:\s?\(.*?\))?\s+(?:расширяет|ищет|ищут|в поиске)',
        r'(?:Компания|Работодатель|Company):\s*([A-ZА-Я][a-zA-Zа-яА-Я0-9\s\.\-]+)',
        r'(?:в|во)\s+([A-ZА-Я][a-zA-Zа-яА-Я0-9\s\.\-]{2,25})'
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.I)
        if match: return match.group(1).strip()
    return "Не указана"

def extract_salary(text):
    text_no_links = re.sub(r'http\S+', '', text)
    numbers = re.findall(r'(?<!\d)(\d[\d\s]{2,6}\d)(?!\d)', text_no_links)
    if not numbers: return None, None
    
    clean_nums = [int(re.sub(r'\s+', '', n)) for n in numbers]
    clean_nums = [n for n in clean_nums if 50000 < n < 10000000]
    
    if len(clean_nums) >= 2:
        return clean_nums[0], clean_nums[1]
    elif len(clean_nums) == 1:
        return clean_nums[0], None
    return None, None

async def run_parser():
    proxy_data = await get_proxy()
    telethon_proxy = None
    
    if proxy_data:
        p_type = socks.SOCKS5 if proxy_data['proxy_type'].lower() == 'socks5' else socks.HTTP
        telethon_proxy = (
            p_type, 
            proxy_data['addr'], 
            proxy_data['port'], 
            True, 
            proxy_data['username'], 
            proxy_data['password']
        )
        logger.info(f"Парсер запускается через прокси: {proxy_data['addr']}")

    client = TelegramClient('ali_parser', API_ID, API_HASH, proxy=telethon_proxy)
    
    try:
        await client.connect()
        if not await client.is_user_authorized(): 
            logger.error("Парсер не авторизован!")
            return

        all_jobs = []
        for channel in SOURCE_CHANNELS:
            try:
                async for message in client.iter_messages(channel, limit=50):
                    if message.text and is_relevant(message.text):
                        raw_text= message.text.strip()
                        lines = raw_text.split('\n')
                        
                        title = clean_text(lines[0])[:255]
                        for line in lines:
                            if "Должность:" in line:
                                title = clean_text(line.replace("Должность:", ""))
                                break
                        
                        company = extract_company(raw_text)
                        for line in lines:
                            if "Компания:" in line:
                                company = clean_text(line.replace("Компания:", ""))
                                break

                        s_min, s_max = extract_salary(raw_text)
                        clean_channel = channel.lstrip('@')
                        post_url = f"https://t.me/{clean_channel}/{message.id}"

                        job = {
                            "source_id": f"{channel}_{message.id}",
                            "position_name": title,       
                            "vacancy_description": clean_text(raw_text), 
                            "company_name_raw": company,
                            "source_type": "telegram",
                            "location": extract_location(raw_text),
                            "contact_social": extract_contact(raw_text),
                            "salary_min": s_min,         
                            "salary_max": s_max,         
                            "salary_currency": "KZT",
                            "is_published": False,
                            "created_at": message.date.replace(tzinfo=None),
                            "created_by": "parser_bot4305", 
                            "org_url": post_url 
                        }
                        all_jobs.append(job)
            except Exception as e:
                logger.warning(f"Ошибка при чтении канала {channel}: {e}")

        if all_jobs:
            await save_jobs_batch(all_jobs, DB_DSN) 
            logger.info(f"Парсер успешно сохранил {len(all_jobs)} вакансий.")
            
    except Exception as e:
        logger.error(f"Критическая ошибка парсера: {e}")
        if proxy_data and ("connection" in str(e).lower() or "proxy" in str(e).lower()):
            await report_ban(proxy_data)
    finally:
        await client.disconnect()