import psycopg2
from psycopg2.extras import execute_values
from Config import settings
import logging

class DBManager:
    def __init__(self):
        self.logger = logging.getLogger(f"lazy_budget.{__name__}")

    def get_conn(self):
        try:
            conn = psycopg2.connect(
                        host=settings.pg_host,
                        port=settings.pg_port,
                        dbname=settings.pg_dbname,
                        user=settings.pg_user,
                        password=settings.pg_password
                    )
            self.logger.info(f'Соединение с БД установлено')
            return conn
            
        except Exception:
            self.logger.exception(f'Не удалось подключиться')

DB = DBManager()