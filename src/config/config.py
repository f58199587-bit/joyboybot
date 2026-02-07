# thanks jepara

import os
from types import SimpleNamespace
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

load_dotenv()


class HandlerContext(SimpleNamespace):
    pass


import weakref


class ActiveSessionManager:
    def __init__(self):
        self._active_sessions = weakref.WeakValueDictionary()

    def add_session(self, user_id: int, client_instance):
        self._active_sessions[user_id] = client_instance

    def get_session(self, user_id: int):
        return self._active_sessions.get(user_id)

    def remove_session(self, user_id: int):
        from ..logs import logger

        if user_id in self._active_sessions:
            del self._active_sessions[user_id]
            logger.warning(f"🗑️ Removed session for user {user_id}")

    def get_list(self):
        return list(self._active_sessions.keys())

    def get_count(self):
        return len(self._active_sessions)

    def get_client(self):
        for user_id in self.get_list():
            client = self.get_session(user_id)
            if client:
                return client
            return None


ctx = HandlerContext()
ctx.session = ActiveSessionManager()


ubot_prefixes = {}
DEFAULT_PREFIXES = [".", ",", "!", "?"]
HELPABLE = {}
DICT_BUTTON = {}
AUTOBC_STATUS = []
AUTOFW_STATUS = []
WaktuJakarta = ZoneInfo("Asia/Jakarta")


IS_JASA_PRIVATE = os.environ.get("IS_JASA_PRIVATE", False)
IS_CURI_DATA = os.environ.get("IS_CURI_DATA", True)
WAJIB_JOIN = list(os.environ.get("WAJIB_JOIN", "vstreid").split())
USENAME_OWNER = os.environ.get("USENAME_OWNER", "@viinotpii")
API_ID = int(os.environ.get("API_ID", 22745137))
MAX_BOT = int(os.environ.get("MAX_BOT", 500))
API_HASH = os.environ.get("API_HASH", "295d9954f2f97040188c0916cfca449f")
BOT_TOKEN = os.environ.get("BOT_TOKEN", "8108636395:AAGl789kh_idY-tjV5d8TkcS2ltemjgxtTA")
BOT_ID = int(BOT_TOKEN.split(":")[0])
API_MAELYN = os.environ.get("API_MAELYN", "90N2Z9TKhY")
API_BOTCAHX = os.environ.get("API_BOTCAHX", "ViiNihBos")
API_GENAI = os.environ.get("API_GENAI", "AIzaSyBLatd-YyIWR4FwITXrzR0Z-5KQAKNXpKQ")
BOT_NAME = os.environ.get("BOT_NAME", "VPremium")
DB_NAME = os.environ.get("DB_NAME", "Vprem")
URL_LOGO = os.environ.get("URL_LOGO", "https://files.catbox.moe/w1xxid.jpg")
BLACKLIST_GCAST = [-1002144027333, -1002773413182, -1002022625433]
SUDO_OWNERS = list(
    map(
        int,
        os.environ.get(
            "SUDO_OWNERS",
            "728409811",
        ).split(),
    )
)
DEVS = list(
    map(
        int,
        os.environ.get(
            "DEVS",
            "728409811",
        ).split(),
    )
)
AKSES_DEPLOY = list(map(int, os.environ.get("AKSES_DEPLOY", "728409811").split()))
OWNER_ID = int(os.environ.get("OWNER_ID", 728409811))
LOG_SELLER = int(os.environ.get("LOG_SELLER", -1002144027333))
LOG_BACKUP = int(os.environ.get("LOG_BACKUP", -1002773413182))
SPOTIFY_CLIENT_ID = os.environ.get("SPOTIFY_CLIENT_ID", "2e132f1ef713453785a321e401c9a779")
SPOTIFY_CLIENT_SECRET = os.environ.get("SPOTIFY_CLIENT_SECRET", "9b3e893f3ffa4f9e9b3eca3713e044c1")
FAKE_DEVS = list(map(int, os.environ.get("FAKE_DEVS", "728409811").split()))
SAWERIA_EMAIL = os.environ.get("SAWERIA_EMAIL", "zulfimhd13@gmail.com")
SAWERIA_USERID = os.environ.get("SAWERIA_USERID", "9c4249e7-cd45-4a69-9f32-26db6aa5bf38")
SAWERIA_USERNAME = os.environ.get("SAWERIA_USERNAME", "viinotpii")
KYNAN = list(
    map(
        int,
        os.environ.get(
            "KYNAN",
            "728409811",
        ).split(),
    )
)
if OWNER_ID not in SUDO_OWNERS:
    SUDO_OWNERS.append(OWNER_ID)
if OWNER_ID not in DEVS:
    DEVS.append(OWNER_ID)
if OWNER_ID not in FAKE_DEVS:
    FAKE_DEVS.append(OWNER_ID)
for P in FAKE_DEVS:
    if P not in DEVS:
        DEVS.append(P)
    if P not in SUDO_OWNERS:
        SUDO_OWNERS.append(P)

ENCRYPTION_KEY_HOLDER = [None]

