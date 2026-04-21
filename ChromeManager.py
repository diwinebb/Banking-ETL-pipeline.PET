import subprocess, time, socket
from selenium.webdriver.chrome.options import Options
import os
from pathlib import Path
import undetected_chromedriver as uc
import logging
from Config import settings

class ChromeManager:
    def __init__(self, profile, downloads):
        self.logger = logging.getLogger(f"lazy_budget.{__name__}")
        self.driver = None
        self.chrome_process = None
        self.profile = profile
        self.downloads = downloads

    def start(self):

        locks = [
            "SingletonLock", 
            "SingletonSocket", 
            "SingletonCookie", 
            "RunningChromeVersion"
        ]
        
        for lock in locks:
            lock_path = self.profile / lock
            if lock_path.exists():
                try:
                    lock_path.unlink()
                    self.logger.info(f"Удален замок: {lock}")
                except Exception:
                    self.logger.exception(f"Не удалось удалить {lock}:")
            
        
        preferences_path = settings.chrome_profile_dir / "Default" / "Preferences"
        if preferences_path.exists():
            try:
                preferences_path.unlink()
                self.logger.info(f"Удален замок: {lock}")
            except Exception:
                self.logger.exception(f"Не удалось удалить {lock}")
                    
        # local_state = self.profile / "Local State"
        # if local_state.exists():
        #     try:
        #         local_state.unlink()
        #         print("Файл Local State очищен для стабильного запуска.")
        #     except:
        #         pass

        opts = uc.ChromeOptions()

        opts.add_argument(f'--user-data-dir={str(self.profile.resolve())}')
        opts.add_argument('--profile-directory=Default') 
        opts.add_argument('--no-first-run')
        opts.add_argument('--no-service-autorun')
        opts.add_argument('--password-store=basic')
        opts.add_argument('--disable-features=SearchEngineChoiceScreen')
        opts.add_argument('--no-default-browser-check')
        opts.add_argument('--remote-debugging-port=9222') 

        prefs = {
            "download.default_directory": str(self.downloads), 
            "download.prompt_for_download": False,       
            "credentials_enable_service": False,    
            "profile.password_manager_enabled": False, 
            "profile.default_content_setting_values.notifications": 2, 
            "translate.enabled": False,
            "download.directory_upgrade": True,
            "safebrowsing.enabled": True                 
        }
        opts.add_experimental_option("prefs", prefs)


        opts.add_argument('--no-sandbox')
        opts.add_argument('--disable-dev-shm-usage')

        opts.add_argument('--headless')  

        self.driver = uc.Chrome(
            options=opts, 
            # version_main=145,
            use_subprocess=True 
        )

        time.sleep(2)
        self.logger.info(f'Завел движок')
        return self.driver
    
    def stop(self):
        if self.driver:
            self.driver.quit()