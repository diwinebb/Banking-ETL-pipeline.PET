import os
import re
import pandas as pd
import hashlib
import subprocess
from pathlib import Path
from Config import settings
import logging


class Transformer:
    def __init__(self):
        self.logger = logging.getLogger(f"lazy_budget.{__name__}")
        
    def generate_hash(self, row):
        clean_desc = re.sub(r'[^a-zA-Zа-яА-Я0-9]', ' ', str(row["description"])).lower()
        clean_desc = " ".join(clean_desc.split())

        payload = f'{row["operation_date"]}{row["amount"]}{row["description"]}{row["card"]}'
        return hashlib.sha256(payload.encode()).hexdigest()
        
    def delete_processed_file(self, data):
            if data is not None:
                try:
                    if data and os.path.exists(data):
                        os.remove(data) 
                        self.logger.info(f"Файл {os.path.basename(data)} успешно удален после обработки.")
                except Exception:
                    self.logger.exception(f"Не удалось удалить файл")
            else:
                self.logger.warning('файл не определен')

    def clean_text(self, text):
        if not isinstance(text, str):
            return text
        
        text = re.sub(r'[\\/]', ' ', text)
        
        text = re.sub(r'[^a-zA-Zа-яА-Я0-9\s.,-]', '', text)
        
        text = re.sub(r'\s+', ' ', text).strip()
        
        return text

class TBankTransformer(Transformer):
        def __init__(self):
            super().__init__()

        def transform(self, data):
            try:
                df = pd.read_csv(data, sep=None, engine='python')
                is_failed = df['Статус'] == 'FAILED'
                df = df[~(is_failed)].reset_index(drop=True)
                
                processed_df = pd.DataFrame()
                processed_df['bank'] = [settings.tbank_name] * len(df)
                processed_df['card'] = df['Номер карты'].fillna('').astype(str)
                processed_df['operation_date'] = pd.to_datetime(df['Дата операции'], dayfirst=True)
                processed_df['amount'] = (df['Сумма операции'].astype(str).str.replace(',', '.').astype(float))
                processed_df['currency'] = df['Валюта операции']
                processed_df['mcc'] = df['MCC'].fillna('').astype(str).str.replace('.0', '', regex=False).str.strip().str[:4]
                processed_df['category'] = df['Категория']
                processed_df['cashback'] = (df['Кэшбэк'].astype(str).str.replace(',', '.').astype(float).fillna(0.0))
                processed_df['description'] = df['Описание'].fillna('')
                processed_df['hash_raw'] = processed_df.apply(self.generate_hash, axis=1)

                final_file = list(processed_df.itertuples(index=False, name=None))
                self.logger.info(f'Файл от {settings.tbank_name} обработан')

                self.delete_processed_file(data)

                return final_file

            except Exception:
                self.logger.exception('Ошибка в обработке выписки tbank')

class AlfaBankTransformer(Transformer):
        def __init__(self):
            super().__init__()

        def classify_category(self, name):
            self.name = str(name).lower()
            
            self.rules = {
                'Продукты': 'Супермаркеты',
                'Прочие расходы': 'Переводы'
            }
            
            for key, category in self.rules.items():
                if key.casefold() in str(name).casefold():
                    return category
                    
            return name

        def transform(self, data):
            try:
                df = pd.read_csv(data, sep=None, engine='python')

                df['Category_Detected'] = df['category'].apply(self.classify_category)
                minuser = df['type'].apply(lambda x: -1 if str(x).strip() == 'Списание' else 1)
                
                processed_df = pd.DataFrame()
                processed_df['bank'] = [settings.alfabank_name] * len(df)
                processed_df['card'] = df['cardNumber'].fillna('').astype(str).str[-5:]
                processed_df['operation_date'] = pd.to_datetime(df.iloc[:, 0], dayfirst=True)
                processed_df['amount'] = df['amount'].astype(float).abs() * minuser
                processed_df['currency'] = 'RUB'
                processed_df['mcc'] = df['mcc'].fillna('').astype(str).str.replace('.0', '', regex=False).str.strip().str[:4]
                processed_df['category'] = df['Category_Detected']
                processed_df['cashback'] = (df['bonusValue'].astype(float).fillna(0.0))
                processed_df['description'] = df['merchant'].fillna('').astype(str).str.lower().str.replace(r'[\\/]', ' ', regex=True).str.replace(r'[^a-zа-я0-9\s.,-]', '', regex=True).str.replace(r'\s+', ' ', regex=True).str.strip()
                processed_df['hash_raw'] = processed_df.apply(self.generate_hash, axis=1)

                final_file = list(processed_df.itertuples(index=False, name=None))
                self.logger.info(f'Файл от {settings.alfabank_name} обработан')

                self.delete_processed_file(data)

                return final_file

            except Exception:
                self.logger.exception('ошибка обработки выписки от альфы')

t = TBankTransformer()
alfa = AlfaBankTransformer()
