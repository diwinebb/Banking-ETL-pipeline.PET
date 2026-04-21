from Config import settings
import requests
import time
import asyncio
import os
from telethon.sync import TelegramClient
from telethon.sessions import StringSession
import logging

class Bot:
    def __init__(self, api_id, tg_api_hash, tg_session, tg_bot_username, token, user_id):
        self.api_id = api_id
        self.tg_api_hash = tg_api_hash
        self.tg_session = tg_session
        self.tg_bot_username = tg_bot_username
        self.token = token
        self.user_id = user_id
        self.logger = logging.getLogger(f"lazy_budget.{__name__}")

    def get_sms(self, timeout=30):

        self.logger.info("Подключаюсь к Telegram и жду код...")
    
        start_time = int(time.time())
        
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        try:
            with TelegramClient(StringSession(self.tg_session), self.api_id, self.tg_api_hash) as client:
                while int(time.time()) - start_time < timeout:
                    try:
                        messages = client.get_messages(self.tg_bot_username, limit=1)
                        if messages:
                            msg = messages[0]
                            msg_date = msg.date.timestamp()
                            if msg_date > start_time:
                                code = "".join(filter(str.isdigit, msg.text))
                                self.logger.info(f"Код получен: {code}")
                                return code
                        self.logger.info("...кода пока нет, жду...")
                        time.sleep(3) 

                    except Exception:
                        self.logger.exception(f"Ошибка внутри цикла")
        finally:
            loop.close()

        self.logger.warning("Время ожидания вышло.")
        return None

    def send_tg_report(self, text):
        if not self.token or not self.user_id:
            return

        url = f"https://api.telegram.org/bot{self.token}/sendMessage"
        payload = {
        "chat_id": self.user_id,
        "text": text,
        "parse_mode": "HTML" 
        }
        try:
            requests.post(url, json=payload)
            self.logger.info(f'Отчет в тг отправлен')
            
        except Exception:
            self.logger.exception(f"Ошибка отправки в ТГ")
