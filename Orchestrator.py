from datetime import datetime
from Config import settings
from banks.TBANK import TBANK
from banks.ALFABANK import ALFABANK
from Transformer import t, alfa
from Loader import Loader
from TGBot import Bot
import logging


class Orchestra:
    def __init__(self, driver, conn):
        self.logger = logging.getLogger(f"lazy_budget.{__name__}")
        self.driver = driver 
        self.conn = conn
        self.balances = []
        self.statements = []
        self.report = []
        self.report.append(f'{datetime.now().strftime("%d-%m-%Y %H:%M")}')
        self.bot = Bot(
            settings.tg_api_id, 
            settings.tg_api_hash, 
            settings.tg_session,
            settings.tg_bot_username,
            settings.tg_bot_token, 
            settings.tg_user_id
        )
       
    def tbank(self):
        try:
            tbank = TBANK(self.driver, self.bot, settings.tbank_name)

            tbank.login(
                settings.tbank_url,
                settings.tbank_phone_number,
                settings.tbank_username,
                settings.tbank_password,
                settings.tbank_code
            )
            
            tbank_balances = tbank.get_balance(
                settings.tbank_token_universal,
                settings.tbank_main_account_id,
                settings.tbank_savings_account_id,
                settings.tbank_iis_account_id,
                settings.tbank_bonds_account_id,
                settings.tbank_stocks_account_id
            )
            self.balances.extend(tbank_balances)

            tbank_statement_file = tbank.download_statement(
                settings.tbank_url_history,
                settings.chrome_downloads_dir
            )
        
            tbank_statement = t.transform(tbank_statement_file)
            self.statements.extend(tbank_statement)
            
        except Exception:
            self.logger.exception(f'Произошла ошибка в процессе обработки Т-Банка')
            self.bot.send_tg_report('Скрипт упал на Тбанке')

    def alfabank(self):
        try:
            alfabank = ALFABANK(self.driver, self.bot, settings.alfabank_name)

            alfabank.login(
                settings.alfabank_url,
                settings.alfabank_phone_number,
                settings.alfabank_card_number,
                settings.alfabank_code
            )

            alfabank_balances = alfabank.get_balance(settings.alfabank_url)
            print(alfabank_balances)
            self.balances.extend(alfabank_balances)
            print(self.balances)
            
            # alfabank_statement_file = alfabank.download_statement(
            #     settings.alfabank_url_history,
            #     settings.chrome_downloads_dir
            # )

            # alfabank_statement = alfa.transform(alfabank_statement_file)
            # self.statements.extend(alfabank_statement)

        except Exception:
            self.logger.exception(f'Произошла ошибка в процессе обработки АльфаБанка')
            self.bot.send_tg_report('Скрипт упал на Альфабанке')

    def load(self): 
        now = datetime.now()
        first_day_of_the_month = datetime.strptime(f'{now.year}-{now.month}-01', '%Y-%m-%d').day

        try:
            load = Loader(self.conn)
        
            if self.balances:
                load.update_balance(self.balances)

            if self.statements:
                load.load_statements(self.statements)

            if now.day == first_day_of_the_month:
                total = sum(row[1] for row in self.balances)
                total_snap = (datetime.now().date(), total)
                load.add_snapshot(total_snap)
        except Exception:
            self.logger.exception(f'Произошла ошибка в процессе загрузки в БД')
            self.bot.send_tg_report('Скрипт упал на этапе загрузки')

    # def get_report(self):
#       return "\n".join(self.report)[:4000]


