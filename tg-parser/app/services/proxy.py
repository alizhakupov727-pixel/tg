# app/services/proxy.py
import httpx
import os
import logging

PROXY_POOL_URL = os.getenv("PROXY_POOL_URL", "http://proxy-pool-service") # URL сервиса прокси
logger = logging.getLogger(__name__)

async def get_proxy():
    """Запрашивает прокси у сервиса пула"""
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.get(f"{PROXY_POOL_URL}/get-proxy")
            if resp.status_code == 200:
                data = resp.json()
                # Telethon требует формат словаря
                # data format: {'type': 'http', 'addr': '1.2.3.4', 'port': 8080, ...}
                return {
                    'proxy_type': data['type'], 
                    'addr': data['host'], 
                    'port': int(data['port']),
                    'username': data.get('user'),
                    'password': data.get('pass')
                }
    except Exception as e:
        logger.error(f"Failed to get proxy: {e}")
    return None

async def report_ban(proxy_data: dict):
    """Сообщает о бане прокси"""
    if not proxy_data:
        return
    try:
        # Формируем строку прокси обратно для репорта, если API пула принимает строку
        proxy_str = f"{proxy_data['addr']}:{proxy_data['port']}" 
        async with httpx.AsyncClient() as client:
            await client.post(f"{PROXY_POOL_URL}/ban", json={"proxy": proxy_str})
            logger.warning(f"Reported ban for proxy: {proxy_str}")
    except Exception as e:
        logger.error(f"Failed to report ban: {e}")