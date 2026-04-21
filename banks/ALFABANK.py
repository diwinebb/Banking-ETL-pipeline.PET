from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import StaleElementReferenceException, ElementClickInterceptedException, TimeoutException
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.action_chains import ActionChains 
import time
from datetime import datetime
import re
import os
from pathlib import Path
import pandas as pd
import logging

class ALFABANK:
    def __init__(self, driver, bot, bank_name):
        self.logger = logging.getLogger(f"lazy_budget.{__name__}")
        self.driver = driver
        self.bot = bot
        self.bank_name = bank_name

    def login(self, alfabank_url, alfabank_phone_number, alfabank_card_number, alfabank_code):
        self.driver.get(alfabank_url)
        time.sleep(3)

        wait = WebDriverWait(self.driver, 15)
            
        wait.until(EC.presence_of_element_located((By.TAG_NAME, "body")))

        is_full_auth = len(self.driver.find_elements(By.CSS_SELECTOR, 'input[data-test-id="phoneInput"]')) > 0
        is_code_only = len(self.driver.find_elements(By.CSS_SELECTOR, 'input[aria-label="Секретный код"]')) > 0

        if is_full_auth:
            self.logger.info(f'Альфабанк запрашивает смс')
            phone_input = wait.until(
                EC.presence_of_element_located((By.CSS_SELECTOR, 'input[data-test-id="phoneInput"]'))
            )
            phone_input.send_keys(alfabank_phone_number[1:]) 

            submit_btn = wait.until(
                EC.element_to_be_clickable((By.XPATH, "//button[.//span[contains(text(), 'Вперёд')]]"))
            )
            submit_btn.click()
            self.logger.info('Ввел телефон')

            card_input = wait.until(
                EC.presence_of_element_located((By.CSS_SELECTOR, 'input[data-test-id="card-input"]'))
            )
            card_input.send_keys(alfabank_card_number) 

            submit_btn2 = wait.until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, 'button[data-test-id="card-continue-button"]'))
            )
            submit_btn2.click()
            self.logger.info('Ввел номер карты, жду смс')

            sms_code = self.bot.get_sms()

            code_field = wait.until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, 'input[inputmode="numeric"][class*="code-input__input"]'))
            )

            code_field.click()
            code_field.send_keys(sms_code)
            self.logger.info("Ввёл смс, иду дальше")

            submit_btn3 = wait.until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, 'button[data-test-id="trust-device-page-submit-btn"]'))
            )
            submit_btn3.click()
            self.logger.info('Доверяем устройству - да')

            new_pass_input = wait.until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, 'input[data-test-id="new-password"]'))
            )
            self.logger.info("Альфабанк запрашивает установку краткого пароля")
            new_pass_input.send_keys(alfabank_code) 

            new_pass_input_again = wait.until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, 'input[data-test-id="new-password-again"]'))
            )

            new_pass_input_again.send_keys(alfabank_code) 

            save_btn = wait.until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, 'button[data-test-id="submit-button"]'))
            )
            save_btn.click()
            time.sleep(3)

            self.logger.info('Установил краткий пароль')
            
        elif is_code_only:
            self.logger.info(f'Альфабанк запрашивает краткий пароль')
            password_field = wait.until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, 'input[type="password"][aria-label="Секретный код"]'))
            )

            password_field.click()
            password_field.send_keys(alfabank_code) 
        
            submit_btn = wait.until(EC.element_to_be_clickable((By.XPATH, "//button[.//span[contains(text(), 'Вперёд')]]")))
            submit_btn.click()
    
            self.logger.info("Краткий пароль введен.")
            time.sleep(3)
        
        else:
            self.logger.info('Вошел в Альфабанк без паролей')
        time.sleep(3)

    def get_balance(self, alfabank_url):
        self.logger.info(f'Начинаю сбор балансов Альфабанка')
      
        if "dashboard" in self.driver.current_url:
            self.logger.info("Уже на странице Дашборда, пропускаю лишний переход.")
        else:
            self.logger.info(f"Перехожу на {alfabank_url}...")
            self.driver.get(alfabank_url)
            WebDriverWait(self.driver, 15).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, '[data-test-id="main-page-layout"]'))
            )

        time.sleep(2) 

        accounts = {}

        product_sections = self.driver.find_elements(By.CSS_SELECTOR, "section[data-test-id^='product-view-component-']")

        for section in product_sections:
            try:
                name_element = section.find_element(By.CSS_SELECTOR, "p.SaH2t")
                name = name_element.text.strip()

                amount_container = section.find_element(By.CSS_SELECTOR, "[data-test-id='product-view-amount']")
                
                raw_amount = amount_container.text.strip()

                clean_amount = raw_amount.replace('\u205f', '').replace('\u2009', '').replace('\n', '').replace(',', '.').replace('₽', '')
                clean_amount = float(clean_amount)
                
                if name and clean_amount:
                    accounts[name] = clean_amount

            except Exception as e:
                continue

        accounts = pd.DataFrame(accounts.items(), columns=['placement', 'amount'])
        accounts['holder'] = 'alfabank'

        self.logger.info(f'Балансы Альфабанка собраны')

        return list(accounts.itertuples(index=False, name=None))
        
    def download_statement(self, alfabank_url_history, chrome_downloads_dir):
        self.logger.info(f'Начало процесса получения выписки Альфабанка')
        
        self.driver.get(alfabank_url_history)
        time.sleep(3)

        try:
            xpath_menu = "//span[contains(text(), 'Скачать выписку')]"
            wait = WebDriverWait(self.driver, 10)
            menu = wait.until(EC.element_to_be_clickable((By.XPATH, xpath_menu)))
            menu.click()

            xpath_csv = "//span[contains(text(), 'CSV')]"
            csv = wait.until(EC.element_to_be_clickable((By.XPATH, xpath_csv)))
            csv.click()

            xpath_period = "//span[contains(text(), '3 месяца')]"
            period = wait.until(EC.element_to_be_clickable((By.XPATH, xpath_period)))
            period.click()
            
            download_btn = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "button[data-test-id='get-account-reports-button']")))
            download_btn.click()
            self.logger.info("Скачал выписку alfabank")
            time.sleep(2)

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
                self.logger.exception(f"Не удалось переименовать. Ошибка")

        except Exception :
            self.logger.exception(f"Не удалось нажать")