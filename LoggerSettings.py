import logging
import logging.config
from pathlib import Path
from logging.handlers import TimedRotatingFileHandler
from Config import settings

def setup_logging():
    logs_dir = settings.logs_dir
    logs_dir.mkdir(parents=True, exist_ok=True)

    log_file = logs_dir / "app.log"

    LOGGING_CONFIG = {
        "version": 1,
        "disable_existing_loggers": False,

        "formatters": {
            "standard": {
                "format": "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
            },
            "simple": {
                "format": "%(levelname)s: %(message)s"
            },
        },

        "handlers": {
            "file": {
                "class": "logging.handlers.TimedRotatingFileHandler",
                "filename": str(log_file),
                "when": "midnight",
                "interval": 1,
                "backupCount": 7,
                "encoding": "utf-8",
                "formatter": "standard",
            },
            "console": {
                "class": "logging.StreamHandler",
                "formatter": "simple",
            },
        },

        "loggers": {
            "lazy_budget": {
                "handlers": ["file", "console"],
                "level": "INFO",
                "propagate": False,
            },
        },

        "root": {
            "handlers": ["console"],
            "level": "WARNING",
        },
    }

    logging.config.dictConfig(LOGGING_CONFIG)