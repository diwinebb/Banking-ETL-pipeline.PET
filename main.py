from Config import settings
from LoggerSettings import setup_logging
from ChromeManager import ChromeManager
from DBManager import DB
from datetime import datetime
from pathlib import Path

from Orchestrator import Orchestra
import logging

def main():
    setup_logging()
    logger = logging.getLogger("lazy_budget")

    logger.info("~~~~~~~~~~~~~~~~~~~~ Начало работы ~~~~~~~~~~~~~~~~~~~~")

    chrome_manager = ChromeManager(settings.chrome_profile_dir, settings.chrome_downloads_dir)    
    conn = None
    driver = None

    try:
        driver = chrome_manager.start()
        conn = DB.get_conn()

        orchestra = Orchestra(driver, conn)

        orchestra.tbank()
        # orchestra.alfabank()
        orchestra.load()


    except Exception:
        logger.exception(f"Критическая ошибка в процессе")

    finally:
        if conn:
            conn.close()
            logger.info('Соединение с БД закрыто.')
        if driver:
            chrome_manager.stop()
            logger.info('Браузер закрыт.')

        logger.info('~~~~~~~~~~~~~~~~~~~~ Завершение работы ~~~~~~~~~~~~~~~~~~~~')
        

if __name__ == '__main__':
    main()