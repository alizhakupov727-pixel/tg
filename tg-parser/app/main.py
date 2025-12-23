from fastapi import FastAPI
import asyncio
from app.parser import run_parser

app = FastAPI(title="Telegram Parser")

@app.post("/run")
async def run():
    asyncio.create_task(run_parser())
    return {"status": "started"}
