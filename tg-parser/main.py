from fastapi import FastAPI
import asyncio
import logging
from parser import run_parser

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Telegram Parser")

async def scheduler():
    """Бесконечный цикл для автоматического парсинга"""
    logger.info("Background scheduler started")
    while True:
        try:
            logger.info("Starting automatic parsing cycle...")
            await run_parser()
            logger.info("Parsing cycle finished. Sleeping for 20 minutes...")
        except Exception as e:
            logger.error(f"Scheduler error: {e}")
        
        await asyncio.sleep(1200)

@app.on_event("startup")
async def startup_event():
    asyncio.create_task(scheduler())

@app.post("/run")
async def run():
    asyncio.create_task(run_parser())
    return {"status": "manual run started"}