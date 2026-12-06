# app/core/logging.py — Structured Enterprise Logging
import logging
import sys
from datetime import datetime
from app.config import settings

class StructuredFormatter(logging.Formatter):
    """Clean, high-visibility formatter with ISO timestamps and log levels."""
    
    COLORS = {
        "DEBUG": "\033[36m",    # Cyan
        "INFO": "\033[32m",     # Green
        "WARNING": "\033[33m",  # Yellow
        "ERROR": "\033[31m",    # Red
        "CRITICAL": "\033[41m", # Red Background
    }
    RESET = "\033[0m"

    def format(self, record):
        time_str = datetime.fromtimestamp(record.created).strftime("%Y-%m-%d %H:%M:%S")
        level_name = record.levelname
        color = self.COLORS.get(level_name, "")
        reset = self.RESET if color else ""
        
        prefix = f"[{time_str}] [{color}{level_name:^8}{reset}] [{record.name}]:"
        message = record.getMessage()
        if record.exc_info:
            message += "\n" + self.formatException(record.exc_info)
        return f"{prefix} {message}"

def setup_logging():
    """Initializes root application logger."""
    root_logger = logging.getLogger("srhu")
    log_level = logging.DEBUG if settings.DEBUG else logging.INFO
    root_logger.setLevel(log_level)
    
    # Avoid duplicate handlers
    if not root_logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(StructuredFormatter())
        root_logger.addHandler(handler)
        
    return root_logger

logger = setup_logging()

