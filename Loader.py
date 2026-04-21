import os
import psycopg2
from psycopg2.extras import execute_values
from psycopg2 import OperationalError
import logging

class Loader:
    def __init__(self, conn):
        self.logger = logging.getLogger(f"lazy_budget.{__name__}")
        self.conn = conn
    
    def load_statements(self, statement_data):
        try:
            with self.conn:
                with self.conn.cursor() as cur:
                    insert_query = """
                        INSERT INTO data.transactions
                        (
                            bank, card, operation_date, amount, currency, mcc, category, cashback, description, hash_raw 
                        )
                        VALUES %s
                        ON CONFLICT (hash_raw) 
                        DO UPDATE SET 
                        cashback = EXCLUDED.cashback
                        WHERE data.transactions.cashback IS DISTINCT FROM EXCLUDED.cashback;
                        """
                    execute_values(cur, insert_query, statement_data, page_size=1000)
                    added_values = cur.rowcount
            self.logger.info(f'Успешно загрузил строк выписки: {added_values}')

        except Exception:
            self.logger.exception(f'Ошибка загрузки транзакций')

    def update_balance(self, balance_data):
        try:
            with self.conn:
                with self.conn.cursor() as cur:
                    query = """
                    INSERT INTO data.networth (placement, amount, holder)
                    VALUES %s
                    ON CONFLICT (placement, holder) 
                    DO UPDATE SET 
                    amount = EXCLUDED.amount;
                    """
                    execute_values(cur, query, balance_data, page_size=1000)
            self.logger.info(f'Успешно обновил баланс')

        except Exception:
            self.logger.exception(f'Ошибка обновления балансов в БД')

    def add_snapshot(self, total):
        try:
            with self.conn:
                with self.conn.cursor() as cur:
                    query = 'insert into data.capital (snapshot_date, total_balance) values (%s, %s) on conflict (snapshot_date) do nothing'
                    cur.execute(query, total)
                    self.conn.commit()
            self.logger.info(f'Снапшот загружен')
        except Exception:
            self.logger.exception(f"Ошибка в снапшоте")

    



    