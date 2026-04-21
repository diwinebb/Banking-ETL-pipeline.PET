from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field
from pathlib import Path
import logging 

class Settings(BaseSettings):
    # TBANK
    tbank_name: str = Field(alias='TBANK_NAME')
    tbank_username: str = Field(alias='TBANK_USERNAME')
    tbank_password: str = Field(alias='TBANK_PASSWORD')
    tbank_phone_number: str = Field(alias='TBANK_PHONE_NUMBER')
    tbank_code: str = Field(alias='TBANK_CODE')
    tbank_url: str = Field(alias='TBANK_URL')
    tbank_url_history: str = Field(alias='TBANK_URL_HISTORY')
    tbank_token_universal: str = Field(alias='TBANK_TOKEN_UNIVERSAL')
    tbank_main_account_id: str = Field(alias='TBANK_MAIN_ACCOUNT_ID')
    tbank_savings_account_id: str = Field(alias='TBANK_SAVINGS_ACCOUNT_ID')
    tbank_iis_account_id: str = Field(alias='TBANK_IIS_ACCOUNT_ID')
    tbank_bonds_account_id: str = Field(alias='TBANK_BONDS_ACCOUNT_ID')
    tbank_stocks_account_id: str = Field(alias='TBANK_STOCKS_ACCOUNT_ID')

    # ALFABANK
    alfabank_name: str = Field(alias='ALFABANK_NAME')
    alfabank_code: str = Field(alias='ALFABANK_CODE')
    alfabank_url: str = Field(alias='ALFABANK_URL')
    alfabank_url_history: str = Field(alias='ALFABANK_URL_HISTORY')
    alfabank_phone_number: str = Field(alias='ALFABANK_PHONE_NUMBER')
    alfabank_card_number: str = Field(alias='ALFABANK_CARD_NUMBER')


    # TELEGRAM
    # tg_token: str = Field(alias='TG_TOKEN')
    tg_user_id: int = Field(alias='TG_USER_ID')
    tg_bot_username: str = Field(alias='LAZY_BUDGET_BOT_USERNAME')
    tg_bot_token: str = Field(alias='LAZY_BUDGET_BOT_TOKEN')
    tg_api_id: int = Field(alias='APP_API_ID')
    tg_api_hash: str = Field(alias='APP_API_HASH')
    tg_session: str = Field(alias='TG_SESSION')
    
    # DATABASE
    pg_host: str = Field(alias='PG_HOST')
    pg_port: int = Field(alias='PG_PORT')
    pg_dbname: str = Field(alias='PG_DBNAME')
    pg_user: str = Field(alias='PG_USER')
    pg_password: str = Field(alias='PG_PASSWORD')


    # DIRECTIONS
    base_dir: Path = Path(__file__).resolve().parent
    chrome_downloads_dir: Path = Path(__file__).resolve().parent / 'Downloads'
    chrome_profile_dir: Path = Path(__file__).resolve().parent / 'ChromeProfile'
    logs_dir: Path = Path(__file__).resolve().parent / 'logs'
    def model_post_init(self, __context):
            self.chrome_downloads_dir.mkdir(parents=True, exist_ok=True)
            self.chrome_profile_dir.mkdir(parents=True, exist_ok=True)
            self.logs_dir.mkdir(parents=True, exist_ok=True)
            




    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parent / ".env",
        extra="ignore"
    )

settings = Settings()