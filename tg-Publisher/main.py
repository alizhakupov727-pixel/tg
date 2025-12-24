from fastapi import FastAPI
import asyncio
from publisher import publish

app = FastAPI(title="Telegram Publisher")

@app.post("/publish")
async def run_publish():
    asyncio.create_task(publish())
    return {"status": "publishing started"}
