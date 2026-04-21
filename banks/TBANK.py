from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import StaleElementReferenceException, ElementClickInterceptedException
from selenium.webdriver.common.action_chains import ActionChains 
import time
from datetime import datetime, timedelta
import re
import pandas as pd
import http.client
import json
import os
import ssl
from TGBot import Bot
from pathlib import Path
import logging


class TBANK:
    def __init__(self, driver, bot, bank_name):
        self.logger = logging.getLogger(f"lazy_budget.{__name__}")
        self.driver = driver
        self.base_path = os.path.dirname(os.path.abspath(__file__))
        self.cert_file = os.path.join(self.base_path, 'tbank_bundle.pem') 
        self.context = ssl.create_default_context(cafile=self.cert_file)
        self.bot = bot
        self.bank_name = bank_name

    def login(self, tbank_url, tbank_phone_number, tbank_username, tbank_password, tbank_code):
        self.driver.get(tbank_url)
        time.sleep(2)

        wait = WebDriverWait(self.driver, 15)
        try:
            wait.until(EC.presence_of_element_located((By.TAG_NAME, "body")))
        except Exception:
            self.logger.exception("Страница не загрузилась")
            return

        is_phone_screen = len(self.driver.find_elements(By.CSS_SELECTOR, '[automation-id="phone-input"]')) > 0
        is_pin_screen = len(self.driver.find_elements(By.ID, "pinCode0")) > 0 or \
                        len(self.driver.find_elements(By.CSS_SELECTOR, '[automation-id="pin-code-input-0"]')) > 0

        if is_phone_screen: 
            self.logger.info(f'ТБанк запрашивает смс')

            phone_field = wait.until(
                EC.presence_of_element_located((By.CSS_SELECTOR, '[automation-id="phone-input"]'))
            )
            phone_field.click()
            phone_field.send_keys(tbank_phone_number)

            submit_btn = wait.until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, '[automation-id="button-submit"]'))
            )

            submit_btn.click()
            self.logger.info("Ввёл телефон, жду смс")

            sms_code = self.bot.get_sms()

            code_field = wait.until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, '[automation-id="otp-input"]'))
            )

            code_field.click()
            code_field.send_keys(sms_code)

            self.logger.info("Ввёл смс, иду дальше")

            pass_field = wait.until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, '[automation-id="password-input"]'))
            )
            self.logger.info("ТБанк запрашивает пароль")

            pass_field.click()
            pass_field.send_keys(tbank_password)

            submit_btn2 = wait.until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, '[automation-id="button-submit"]'))
            )

            submit_btn2.click()
            self.logger.info("Ввёл пароль, иду дальше")

            input_0 = wait.until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, '[automation-id="pin-code-input-0"]'))
            )
            self.logger.info("ТБанк запрашивает установку краткого пароля")

            input_0.click()
            time.sleep(0.5)

            for digit in str(tbank_code):
                self.driver.switch_to.active_element.send_keys(digit)
                time.sleep(0.3)

            submit_btn3 = wait.until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, '[automation-id="button-submit"]'))
            )

            submit_btn3.click()
            self.logger.info("Установил краткий пароль")
            time.sleep(2)

        elif is_pin_screen:
            self.logger.info(f'ТБанк запрашивает краткий пароль')
            try:
                input_0 = WebDriverWait(self.driver, 10).until(
                EC.element_to_be_clickable((By.ID, "pinCode0"))
                )
                input_0.click()
                time.sleep(0.5)

                for digit in str(tbank_code):
                    self.driver.switch_to.active_element.send_keys(digit)
                    time.sleep(0.3)
                
                self.logger.info("Ввёл краткий пароль")
                time.sleep(2)

            except Exception:
                self.logger.exception("Элемент заголовка не найден на странице")
        else:
            self.logger.info('Вошёл в ТБанк без паролей')
        time.sleep(2)        

    def get_balance(
        self,
        tbank_token_universal, 
        tbank_main_account_id, 
        tbank_savings_account_id,
        tbank_iis_account_id,
        tbank_bonds_account_id,
        tbank_stocks_account_id
    ):
        self.logger.info("Начинаю процедуру сбора балансов ТБанка")
        def to_num(data):
            if not data: return 0.0
            units = int(data.get('units', 0))
            nano = int(data.get('nano', 0))
            return units + nano / 1e9
        
        def view_bank_accounts():
            conn = http.client.HTTPSConnection("invest-public-api.tbank.ru", context=self.context)
            payload = json.dumps({})
            headers = {
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            'Authorization': f'Bearer {tbank_token_universal}'
            }
            conn.request("POST", "/rest/tinkoff.public.invest.api.contract.v1.UsersService/GetBankAccounts", payload, headers)
            res = conn.getresponse()
            data = res.read()
            if res.status == 200:
                return json.loads(data.decode("utf-8"))
            elif res.status == 401:
                self.logger.warning("Ошибка: Токен невалиден или просрочен.")
            elif res.status == 429:
                self.logger.warning("Ошибка: Слишком много запросов (Rate Limit).")
            else:
                self.logger.warning(f"Ошибка API: Статус {res.status}")
                self.logger.warning(data.decode("utf-8")) 
            return None

        accounts = {}
        
        bankaccounts = view_bank_accounts().get('bankAccounts', [])

        for acc in bankaccounts:
            if acc.get('id') == tbank_main_account_id:
                for el in acc:
                    money = acc.get('money')
                    for el in money:
                        units = el.get('units')
                        nano = el.get('nano')
                        accounts['Основной счет'] = float(int(units) + int(nano) / 1e9)
            if acc.get('id') == tbank_savings_account_id:
                for el in acc:
                    money = acc.get('money')
                    for el in money:
                        units = el.get('units')
                        nano = el.get('nano')
                        accounts['Накопительный счет'] = float(int(units) + int(nano) / 1e9)
        self.logger.info('Банковские счета обработаны')

        def view_investment_accounts(acc_id):
            conn = http.client.HTTPSConnection("invest-public-api.tbank.ru", context=self.context)
            payload = json.dumps({
            "accountId": f'{acc_id}',
            "currency": "RUB"
            })
            headers = {
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            'Authorization': f'Bearer {tbank_token_universal}'
            }
            service = 'GetPortfolio'
            conn.request("POST", f"/rest/tinkoff.public.invest.api.contract.v1.OperationsService/{service}", payload, headers)
            res = conn.getresponse()
            data = res.read()

            if res.status == 200:
                return json.loads(data.decode("utf-8"))
            elif res.status == 401:
                self.logger.warning("Ошибка: Токен невалиден или просрочен.")
            elif res.status == 429:
                self.logger.warning("Ошибка: Слишком много запросов (Rate Limit).")
            else:
                self.logger.warning(f"Ошибка API: Статус {res.status}")
                self.logger.warning(data.decode("utf-8")) 
            return None

        accounts['ИИС'] = to_num(
            view_investment_accounts(tbank_iis_account_id).get('totalAmountPortfolio')
        )
        accounts['Облигации'] = to_num(
            view_investment_accounts(tbank_bonds_account_id).get('totalAmountPortfolio')
        )
        accounts['Акции'] = to_num(
            view_investment_accounts(tbank_stocks_account_id).get('totalAmountPortfolio')
        )
        self.logger.info('Инвестиционные счета обработаны')
                
        accounts = pd.DataFrame(accounts.items(), columns=['placement', 'amount'])
        accounts['holder'] = self.bank_name
        time.sleep(2)
        self.logger.info('Балансы ТБанка собраны')
        return list(accounts.itertuples(index=False, name=None))

    def download_statement(self, tbank_url_history, chrome_downloads_dir):
        self.logger.info('Начало процесса получения выписки ТБанка')

        self.driver.get(tbank_url_history)
        
        time.sleep(2)

        def select_dates_from_calendar(driver, start_date_str, end_date_str):

            def get_element_safely(xpath, timeout=10):
                return WebDriverWait(driver, timeout).until(
                    EC.element_to_be_clickable((By.XPATH, xpath))
                )

            def navigate_to_month(target_month_year, direction='back'):
                target_month_year_lower = target_month_year.lower()
                for i in range(24): 
                    try:
                        header = get_element_safely("//header[@data-qa-type='uikit/calendar.header']", 5)
                        current_month_text = header.text.strip().lower()

                        if target_month_year_lower in current_month_text:
                            return True 
                        
                        back_xpath = "//*[local-name()='svg' and .//*[contains(@d, 'm3.5 8')]]/ancestor::*[contains(@tabindex, '0') or self::button]"
                        prev_btn = driver.find_element(By.XPATH, back_xpath)
                        
                        driver.execute_script("arguments[0].click();", prev_btn)
                        time.sleep(0.5) 
                    except Exception as e:
                        self.logger.warning(f"Попытка {i}: ошибка навигации. {e}")
                        break
                self.logger.error(f"Не удалось найти месяц {target_month_year}.")
                return False

            def click_day_by_date_attr(date_string):
                date_xpath = f"//span[@data-date='{date_string}']"
                
                for attempt in range(5):
                    try:
                        day_el = get_element_safely(date_xpath, 5)
                        
                        ActionChains(driver).move_to_element(day_el).click().perform()
                        return True
                        
                    except (StaleElementReferenceException, ElementClickInterceptedException) as e:
                        self.logger.warning(f"Элемент устарел или перекрыт, повторяю поиск... {e}")
                        time.sleep(0.5) 
                    except Exception as e:
                        self.logger.error(f"ERROR: Критическая ошибка при клике по дате {date_string} (попытка {attempt + 1}): {e}")
                        break
                return False

            month = {
            "01": "январь",
            "02": "февраль",
            "03": "март",
            "04": "апрель",
            "05": "май",
            "06": "июнь",
            "07": "июль",
            "08": "август",
            "09": "сентябрь",
            "10": "октябрь",
            "11": "ноябрь",
            "12": "декабрь"
            }

            try:
                date_obj = datetime.strptime(end_date_str, '%Y-%m-%d')
                m_key = date_obj.strftime('%m')
                year = date_obj.strftime('%Y')
                end_month_year= f'{month[m_key]} {year}'
                if not navigate_to_month(end_month_year, direction='back'): return False
                if not click_day_by_date_attr(end_date_str): return False
                time.sleep(0.5) 
                
                date_obj = datetime.strptime(start_date_str, '%Y-%m-%d')
                m_key = date_obj.strftime('%m')
                year = date_obj.strftime('%Y')
                start_month_year = f'{month[m_key]} {year}'
                if not navigate_to_month(start_month_year, direction='back'): return False
                if not click_day_by_date_attr(start_date_str): return False
                time.sleep(0.5)

                done_btn = get_element_safely("//button[contains(., 'Готово')]", 10)
                ActionChains(driver).move_to_element(done_btn).click().perform()
                return True
                
            except Exception:
                self.logger.exception(f"Критическая ошибка при выборе диапазона")
                return False

        date_chip = WebDriverWait(self.driver, 15).until(
            EC.element_to_be_clickable((By.XPATH, "//button[@data-qa-type='date-chip']"))
        )
        date_chip.click()
        time.sleep(1) 

        select_dates_from_calendar(
            self.driver,
            (datetime.now().date() - timedelta(days=30)).strftime('%Y-%m-%d'),
            datetime.now().date().strftime('%Y-%m-%d')
        )
        time.sleep(1.5)

        try:
            export_btn = WebDriverWait(self.driver, 15).until(
                EC.element_to_be_clickable((By.XPATH, "//button[contains(@data-qa-type, 'export')] | //button[contains(., 'Экспорт')]"))
            )
            export_btn.click()
            
            csv_option = WebDriverWait(self.driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, "//div[contains(text(), 'CSV')] | //button[contains(., 'CSV')]"))
            )
            csv_option.click()
            
            time.sleep(2)
            self.logger.info("Файл CSV скачан!")

            try:
                files = list(Path(chrome_downloads_dir).glob('*.csv', case_sensitive=False))
                if not files:
                    self.logger.error("Файлы не найдены")
                    return None

                last_file = max(files, key=os.path.getctime)

                timestamp = time.strftime("%d.%m.%Y_%H:%M")
                new_name = f"{self.bank_name}_{timestamp}{last_file.suffix}"
                new_path = last_file.parent / new_name
                last_file.rename(new_path)

                self.logger.info(f"Файл переименован: {new_name}")
                return new_path

            except Exception:
                self.logger.exception(f"Не удалось переименовать. Ошибка: ")

        except Exception:
            self.logger.exception(f"Не удалось найти кнопку экспорта. Ошибка: ")

        




