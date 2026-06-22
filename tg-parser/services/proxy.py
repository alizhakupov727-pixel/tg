import os
import logging

logger = logging.getLogger(__name__)

async def get_proxy():
    """
    Берет данные прокси из переменных окружения (файла .env).
    """
    try:
        addr = os.getenv("PROXY_ADDR")
        if not addr:
            return None

        return {
            'proxy_type': os.getenv("PROXY_TYPE", "socks5").lower(), 
            'addr': addr, 
            'port': int(os.getenv("PROXY_PORT", 1080)),
            'username': os.getenv("PROXY_USER"),
            'password': os.getenv("PROXY_PASS")
        }
    except Exception as e:
        logger.error(f"Ошибка при получении данных прокси из ENV: {e}")
        return None

async def report_ban(proxy_data: dict):
    if proxy_data:
        logger.warning(f"ПРОКСИ ЗАБАНЕН: {proxy_data.get('addr')}")