import logging
import sys
from logging.handlers import RotatingFileHandler

from src.config import BOT_NAME


class Colors:
    GREEN = "\033[92m"
    BLUE = "\033[94m"
    YELLOW = "\033[93m"
    RED = "\033[91m"
    GREY = "\033[90m"
    END = "\033[0m"


class ColorFormatter(logging.Formatter):
    LEVEL_COLORS = {
        "INFO": Colors.GREEN,
        "WARNING": Colors.YELLOW,
        "ERROR": Colors.RED,
        "DEBUG": Colors.BLUE,
    }

    def format(self, record):
        time_str = self.formatTime(record, "%H:%M:%S")

        levelname = record.levelname
        color = self.LEVEL_COLORS.get(levelname, Colors.END)

        colored_levelname = f"{color}{levelname}{Colors.END}"

        return f"{Colors.GREY}[{time_str}]{Colors.END} [{colored_levelname}] {record.getMessage()}"


logger = logging.getLogger(BOT_NAME)
logger.setLevel(logging.INFO)

file_formatter = logging.Formatter("[{asctime}] [{levelname}] {message}", style="{", datefmt="%Y-%m-%d %H:%M:%S")

console_formatter = ColorFormatter()

file_handler = RotatingFileHandler("logs.txt", maxBytes=1000000, backupCount=5)
file_handler.setFormatter(file_formatter)

console_handler = logging.StreamHandler(sys.stdout)
console_handler.setFormatter(console_formatter)

logger.addHandler(file_handler)
logger.addHandler(console_handler)

# Mute library berisik
for noisy in ["httpx", "ntgcalls", "pyrogram", "pytgcalls", "aiohttp"]:
    logging.getLogger(noisy).setLevel(logging.ERROR)
