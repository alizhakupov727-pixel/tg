from fastapi import FastAPI
import asyncio
import logging
from parser import run_parser
# ИСПРАВЛЕНО: импортируем правильное имя функции
from web_parser import run_web_parsers 

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

app = FastAPI(title="Multi-Source Job Parser")

async def scheduler():
    logger.info("🚀 Background scheduler started")
    while True:
        try:
            # 1. Телеграм
            logger.info("📡 Starting Telegram Parsing...")
            await run_parser()
            
            # 2. Веб-сайты (Indeed/Glassdoor)
            logger.info("🌐 Starting Web Parsing (Indeed/Glassdoor)...")
            await run_web_parsers() 
            
            logger.info("✅ Cycle finished successfully. Sleeping for 30 minutes...")
        except Exception as e:
            logger.error(f"❌ Scheduler error: {e}")
            # Если произошла ошибка, подождем минуту перед рестартом, чтобы не заспамить логи
            await asyncio.sleep(60) 
        
        # Ждем 30 минут перед следующим полным циклом
        await asyncio.sleep(1800) 

@app.on_event("startup")
async def startup_event():
    # Запускаем планировщик в фоне
    asyncio.create_task(scheduler())

@app.get("/health")
async def health():
    return {"status": "ok", "message": "Parser is running"}

@app.post("/run")
async def run_manually():
    # Ручной запуск через API если нужно
    asyncio.create_task(run_parser())
    asyncio.create_task(run_web_parsers())
    return {"status": "all parsers started manually"}