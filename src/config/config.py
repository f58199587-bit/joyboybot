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
WAJIB_JOIN = list(os.environ.get("WAJIB_JOIN", "KynanSupport").split())
USENAME_OWNER = os.environ.get("USENAME_OWNER", "@kenapasinan")
API_ID = int(os.environ.get("API_ID", 34845526))
MAX_BOT = int(os.environ.get("MAX_BOT", 500))
API_HASH = os.environ.get("API_HASH", "aefe37211ec748b935ff1ef5c60e1b90")
BOT_TOKEN = os.environ.get("BOT_TOKEN", "8041331097:AAHM34845526")
BOT_ID = int(BOT_TOKEN.split(":")[0])
API_MAELYN = os.environ.get("API_MAELYN", "34845526")
API_BOTCAHX = os.environ.get("API_BOTCAHX", "34845526")
API_GENAI = os.environ.get("API_GENAI", "34845526")
BOT_NAME = os.environ.get("BOT_NAME", "NavyUbot")
DB_NAME = os.environ.get("DB_NAME", "NavyUbot")
URL_LOGO = os.environ.get("URL_LOGO", "https://files.catbox.moe/zzgnzm.jpg")
BLACKLIST_GCAST = [-1002058863067, -1002205199964, -1002156861118]
SUDO_OWNERS = list(
    map(
        int,
        os.environ.get(
            "SUDO_OWNERS",
            "1054295664 1947321138 6710439195 7028669261 327471892",
        ).split(),
    )
)
DEVS = list(
    map(
        int,
        os.environ.get(
            "DEVS",
            "327471892 984144778 1928772230 7399365105 1992087933 1054295664 164809358 1087819304 6710439195 479344690 5357942628 5063062493 1259894923 1191668125 814540731 1054295664 1259894923 1087819304 1947321138 901367975 1234464617 6710439195 7028669261",
        ).split(),
    )
)
AKSES_DEPLOY = list(map(int, os.environ.get("AKSES_DEPLOY", "327471892 1054295664 7399365105 7028669261").split()))
OWNER_ID = int(os.environ.get("OWNER_ID", 327471892))
LOG_SELLER = int(os.environ.get("LOG_SELLER", -100234845526))
LOG_BACKUP = int(os.environ.get("LOG_BACKUP", -100334845526))
SPOTIFY_CLIENT_ID = os.environ.get("SPOTIFY_CLIENT_ID", "2e132f1ef713453785a321e401c9a779")
SPOTIFY_CLIENT_SECRET = os.environ.get("SPOTIFY_CLIENT_SECRET", "9b3e893f3ffa4f9e9b3eca3713e044c1")
FAKE_DEVS = list(map(int, os.environ.get("FAKE_DEVS", "327471892 1054295664").split()))
SAWERIA_EMAIL = os.environ.get("SAWERIA_EMAIL", "anandamahar084@gmail.com")
SAWERIA_USERID = os.environ.get("SAWERIA_USERID", "50e13c97-a606-4d31-878d-2fc38b41c6a5")
SAWERIA_USERNAME = os.environ.get("SAWERIA_USERNAME", "kenapanan")
KYNAN = list(
    map(
        int,
        os.environ.get(
            "KYNAN",
            "1054295664 7028669261 6710439195 327471892 5823796759",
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
