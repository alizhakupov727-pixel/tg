from telethon import TelegramClient
import os

api_id = 30189949 
api_hash = 'da278b737879ca79278df0add24d959a'

client = TelegramClient('ali_parser', api_id, api_hash)

async def main():
    await client.start()
    print("Авторизация успешна!")

with client:
    client.loop.run_until_complete(main())