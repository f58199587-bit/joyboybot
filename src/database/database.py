"""
encrypted database by method: NsDev (https://github.com/SenpaiSeeker/norsodikin)
Refactored for High Performance (RAM Caching + WAL Mode)
"""

import asyncio
import json
import os
import random
import string
from datetime import datetime, timedelta, timezone
from pathlib import Path

import aiosqlite

from src.config import DB_NAME, ENCRYPTION_KEY_HOLDER

DB_PATH = f"./{DB_NAME}.db"


class DatabaseClient:

    def __init__(self) -> None:
        from src.logs import logger

        self.db_path = Path(DB_PATH)
        self.conn = None
        self.cipher = None
        self._cache = {
            "prefixes": {},  # Cache Prefix
            "variables": {},  # Cache Variabel
            "expired": {},  # Cache Expired Date
            "tokens": {},  # Cache Token
        }
        self._lock = asyncio.Lock()
        self.log = logger

    async def initialize(self):
        from src.helpers import CipherHandler

        if self.cipher is None:
            if not ENCRYPTION_KEY_HOLDER[0]:
                raise ValueError(
                    "Encryption key not set. Please run the bot using start.sh or provide the --key argument."
                )
            self.cipher = CipherHandler(key=ENCRYPTION_KEY_HOLDER[0], method="bytes")

        await self.connect()
        await self._initialize_database()

        await self.preload_cache()

    async def connect(self):
        self.conn = await aiosqlite.connect(self.db_path, check_same_thread=False)
        await self.conn.execute("PRAGMA journal_mode=WAL;")
        await self.conn.execute("PRAGMA synchronous=NORMAL;")
        await self.conn.execute("PRAGMA cache_size=10000;")

    async def _initialize_database(self):
        script = """
        CREATE TABLE IF NOT EXISTS user_prefixes (
            user_id INTEGER PRIMARY KEY,
            prefix TEXT
        );
        CREATE TABLE IF NOT EXISTS variabel (
            _id INTEGER PRIMARY KEY,
            vars TEXT
        );
        CREATE TABLE IF NOT EXISTS expired (
            _id INTEGER PRIMARY KEY,
            expire_date TEXT
        );
        CREATE TABLE IF NOT EXISTS ubotdb (
            user_id TEXT PRIMARY KEY,
            session_string TEXT
        );
        CREATE TABLE IF NOT EXISTS tokens (
            token TEXT PRIMARY KEY,
            owner TEXT,
            created_at TEXT,
            usage_count INTEGER,
            max_usage INTEGER,
            usage_history TEXT
        );
        """
        await self.conn.executescript(script)
        await self.conn.commit()

    async def ensure_connection(self):
        if self.conn is None:
            await self.connect()

    async def preload_cache(self):
        """Memuat data dari Disk ke RAM agar pembacaan instan."""
        self.log.info("🔄 Preloading database to RAM...")

        async with self.conn.execute("SELECT user_id, prefix FROM user_prefixes") as cursor:
            async for row in cursor:
                try:
                    self._cache["prefixes"][row[0]] = json.loads(row[1])
                except:
                    self._cache["prefixes"][row[0]] = [".", ",", "?", "+", "!"]

        async with self.conn.execute("SELECT _id, vars FROM variabel") as cursor:
            async for row in cursor:
                try:
                    self._cache["variables"][row[0]] = json.loads(row[1])
                except:
                    self._cache["variables"][row[0]] = {}

        async with self.conn.execute("SELECT _id, expire_date FROM expired") as cursor:
            async for row in cursor:
                self._cache["expired"][row[0]] = row[1]
        self.log.info(f"✅ Cache Loaded: {len(self._cache['variables'])} users loaded.")

    async def get_pref(self, user_id):
        return self._cache["prefixes"].get(user_id, [".", ",", "?", "+", "!"])

    async def set_pref(self, user_id, prefix):
        self._cache["prefixes"][user_id] = prefix
        await self.ensure_connection()
        json_prefix = json.dumps(prefix)
        async with self.conn.cursor() as cursor:
            await cursor.execute(
                "INSERT OR REPLACE INTO user_prefixes (user_id, prefix) VALUES (?, ?)",
                (user_id, json_prefix),
            )
        await self.conn.commit()

    async def rem_pref(self, user_id):
        if user_id in self._cache["prefixes"]:
            del self._cache["prefixes"][user_id]

        await self.ensure_connection()
        async with self.conn.cursor() as cursor:
            await cursor.execute("DELETE FROM user_prefixes WHERE user_id = ?", (user_id,))
        await self.conn.commit()

    async def set_var(self, bot_id, vars_name, value, query="vars"):
        if bot_id not in self._cache["variables"]:
            self._cache["variables"][bot_id] = {}

        if query not in self._cache["variables"][bot_id]:
            self._cache["variables"][bot_id][query] = {}

        self._cache["variables"][bot_id][query][vars_name] = value

        await self.ensure_connection()
        full_data = self._cache["variables"][bot_id]
        json_data = json.dumps(full_data)

        async with self.conn.cursor() as cursor:
            await cursor.execute(
                "INSERT OR REPLACE INTO variabel (_id, vars) VALUES (?, ?)",
                (bot_id, json_data),
            )
        await self.conn.commit()

    async def get_var(self, bot_id, vars_name, query="vars"):
        user_data = self._cache["variables"].get(bot_id, {})
        return user_data.get(query, {}).get(vars_name)

    async def remove_var(self, bot_id, vars_name, query="vars"):
        user_data = self._cache["variables"].get(bot_id, {})
        if query in user_data and vars_name in user_data[query]:
            del user_data[query][vars_name]

            await self.ensure_connection()
            json_data = json.dumps(user_data)
            async with self.conn.cursor() as cursor:
                await cursor.execute(
                    "INSERT OR REPLACE INTO variabel (_id, vars) VALUES (?, ?)",
                    (bot_id, json_data),
                )
            await self.conn.commit()

    async def all_var(self, user_id, query="vars"):
        user_data = self._cache["variables"].get(user_id, {})
        return user_data.get(query)

    async def rm_all(self, bot_id):
        if bot_id in self._cache["variables"]:
            del self._cache["variables"][bot_id]

        await self.ensure_connection()
        async with self.conn.cursor() as cursor:
            await cursor.execute("DELETE FROM variabel WHERE _id = ?", (bot_id,))
        await self.conn.commit()

    async def get_list_from_var(self, user_id, vars_name, query="vars"):
        vars_data = await self.get_var(user_id, vars_name, query)
        if isinstance(vars_data, list):
            return vars_data
        if isinstance(vars_data, str) and vars_data:
            return [int(x) for x in vars_data.split()]
        return []

    async def add_to_var(self, user_id, vars_name, value, query="vars"):
        vars_list = await self.get_list_from_var(user_id, vars_name, query)
        if value not in vars_list:
            vars_list.append(value)
            await self.set_var(user_id, vars_name, vars_list, query)

    async def remove_from_var(self, user_id, vars_name, value, query="vars"):
        vars_list = await self.get_list_from_var(user_id, vars_name, query)
        if value in vars_list:
            vars_list.remove(value)
            await self.set_var(user_id, vars_name, vars_list, query)

    async def get_expired_date(self, user_id):
        date_str = self._cache["expired"].get(user_id)
        if date_str:
            try:
                return datetime.strptime(date_str, "%Y-%m-%d %H:%M:%S.%f%z")
            except Exception:
                return None
        return None

    async def set_expired_date(self, user_id, expire_date):
        if isinstance(expire_date, str):
            try:
                expire_date = datetime.strptime(expire_date, "%Y-%m-%d %H:%M:%S.%f%z")
            except ValueError:
                expire_date = datetime.strptime(expire_date, "%Y-%m-%d %H:%M:%S.%f")
                expire_date = expire_date.replace(tzinfo=timezone(timedelta(hours=7)))

        formatted_date = expire_date.strftime("%Y-%m-%d %H:%M:%S.%f%z")
        self._cache["expired"][user_id] = formatted_date

        await self.ensure_connection()
        async with self.conn.cursor() as cursor:
            await cursor.execute(
                "INSERT OR REPLACE INTO expired (_id, expire_date) VALUES (?, ?)",
                (user_id, formatted_date),
            )
        await self.conn.commit()

    async def rem_expired_date(self, user_id):
        if user_id in self._cache["expired"]:
            del self._cache["expired"][user_id]

        await self.ensure_connection()
        async with self.conn.cursor() as cursor:
            await cursor.execute("DELETE FROM expired WHERE _id = ?", (user_id,))
        await self.conn.commit()

    async def generate_token(self, user_id: str, length=16, group_size=4, separator="-") -> str:
        await self.ensure_connection()
        characters = string.ascii_uppercase + string.digits
        raw_token = "".join(random.choice(characters) for _ in range(length))
        grouped_token = separator.join(raw_token[i : i + group_size] for i in range(0, length, group_size))
        clean_token = grouped_token.replace(separator, "")

        async with self.conn.cursor() as cursor:
            await cursor.execute(
                """
                INSERT INTO tokens (token, owner, created_at, usage_count, max_usage, usage_history)
                VALUES (?, ?, ?, ?, ?, ?)
            """,
                (
                    clean_token,
                    user_id,
                    datetime.now().isoformat(),
                    0,
                    3,
                    json.dumps([]),
                ),
            )
        await self.conn.commit()
        return grouped_token

    async def get_token(self, user_id: int):
        await self.ensure_connection()
        async with self.conn.cursor() as cursor:
            await cursor.execute(
                "SELECT token, usage_count, max_usage FROM tokens WHERE owner = ?",
                (str(user_id),),
            )
            row = await cursor.fetchone()
            if not row:
                return None
            token, usage_count, max_usage = row
            grouped_token = "-".join(token[i : i + 4] for i in range(0, len(token), 4))
            return {
                "token": grouped_token,
                "usage_count": usage_count,
                "max_usage": max_usage,
                "remaining_usage": max_usage - usage_count,
            }

    async def revoke_token(self, user_id: int, deleted: bool = False):
        await self.ensure_connection()

        async with self.conn.cursor() as cursor:
            await cursor.execute("SELECT COUNT(*) FROM ubotdb WHERE user_id = ?", (user_id,))
            count = await cursor.fetchone()
            if count[0] == 0:
                async with self.conn.cursor() as cursor2:
                    await cursor2.execute("DELETE FROM tokens WHERE owner = ?", (str(user_id),))
                await self.conn.commit()
                return False, "Token dihapus karena userbot tidak ditemukan."

        if deleted:
            async with self.conn.cursor() as cursor:
                await cursor.execute("DELETE FROM tokens WHERE owner = ?", (str(user_id),))
            await self.conn.commit()
            return True, "Token berhasil dihapus."

        async with self.conn.cursor() as cursor:
            await cursor.execute(
                "SELECT token, usage_count, max_usage, usage_history FROM tokens WHERE owner = ?",
                (str(user_id),),
            )
            row = await cursor.fetchone()
            if not row:
                return False, "Token lama tidak ditemukan."

            old_token, usage_count, max_usage, usage_history = row
            await cursor.execute("DELETE FROM tokens WHERE token = ?", (old_token,))
            await self.conn.commit()

        length = 16
        group_size = 4
        separator = "-"
        characters = string.ascii_uppercase + string.digits
        raw_token = "".join(random.choice(characters) for _ in range(length))
        grouped_token = separator.join(raw_token[i : i + group_size] for i in range(0, length, group_size))
        clean_token = grouped_token.replace(separator, "")
        remaining_usage = max_usage - usage_count

        async with self.conn.cursor() as cursor:
            await cursor.execute(
                """
                INSERT INTO tokens (token, owner, created_at, usage_count, max_usage, usage_history)
                VALUES (?, ?, ?, ?, ?, ?)
            """,
                (
                    clean_token,
                    str(user_id),
                    datetime.now().isoformat(),
                    usage_count,
                    max_usage,
                    usage_history,
                ),
            )
        await self.conn.commit()
        return (
            True,
            f"Token berhasil di-revoke dan diganti.\nToken baru: `{grouped_token}`\nSisa penggunaan: {remaining_usage}",
        )

    async def check_token_usage(self, token: str) -> dict:
        await self.ensure_connection()
        clean_token = token.replace("-", "")
        async with self.conn.cursor() as cursor:
            await cursor.execute(
                "SELECT owner, created_at, usage_count, max_usage, usage_history FROM tokens WHERE token = ?",
                (clean_token,),
            )
            row = await cursor.fetchone()
            if not row:
                return {
                    "valid": False,
                    "message": "Token tidak valid",
                    "usage_count": 0,
                    "max_usage": 3,
                    "remaining_usage": 0,
                }
            owner, created_at, usage_count, max_usage, usage_history = row
            return {
                "valid": True,
                "message": "Token valid",
                "usage_count": usage_count,
                "max_usage": max_usage,
                "remaining_usage": max_usage - usage_count,
                "owner": owner,
                "created_at": created_at,
                "usage_history": json.loads(usage_history),
            }

    async def use_token(self, token: str, usage_description: str = "Token digunakan"):
        await self.ensure_connection()
        clean_token = token.replace("-", "")
        async with self.conn.cursor() as cursor:
            await cursor.execute(
                "SELECT usage_count, max_usage, usage_history FROM tokens WHERE token = ?",
                (clean_token,),
            )
            row = await cursor.fetchone()
            if not row:
                return False, "Token tidak valid"
            usage_count, max_usage, usage_history = row
            if usage_count >= max_usage:
                return (
                    False,
                    f"Token telah mencapai batas penggunaan maksimal ({max_usage} kali)",
                )
            usage_count += 1
            history = json.loads(usage_history)
            history.append(
                {
                    "timestamp": datetime.now().isoformat(),
                    "description": usage_description,
                }
            )
            await cursor.execute(
                """
                UPDATE tokens SET usage_count = ?, usage_history = ?
                WHERE token = ?
            """,
                (usage_count, json.dumps(history), clean_token),
            )
        await self.conn.commit()
        return (
            True,
            f"Token berhasil digunakan. Sisa penggunaan: {max_usage - usage_count} kali",
        )

    async def add_ubot(self, user_id, session_string):
        await self.ensure_connection()
        encrypted_session = self.cipher.encrypt(session_string)
        async with self.conn.cursor() as cursor:
            await cursor.execute(
                "INSERT OR REPLACE INTO ubotdb (user_id, session_string) VALUES (?, ?)",
                (user_id, encrypted_session),
            )
        await self.conn.commit()

    async def remove_ubot(self, user_id):
        await self.ensure_connection()
        async with self.conn.cursor() as cursor:
            await cursor.execute("DELETE FROM ubotdb WHERE user_id = ?", (user_id,))
        await self.conn.commit()

    async def get_ubot(self, user_id):
        await self.ensure_connection()
        async with self.conn.cursor() as cursor:
            await cursor.execute(
                "SELECT user_id, session_string FROM ubotdb WHERE user_id = ?",
                (user_id,),
            )
            row = await cursor.fetchone()
            if row:
                user_id_val, encrypted_session = row
                return {
                    "name": str(user_id_val),
                    "session_string": self.cipher.decrypt(encrypted_session),
                }
            return None

    async def get_userbots(self):
        await self.ensure_connection()
        async with self.conn.cursor() as cursor:
            await cursor.execute("SELECT user_id, session_string FROM ubotdb WHERE user_id IS NOT NULL")
            rows = await cursor.fetchall()
            return [
                {
                    "name": str(user_id),
                    "session_string": self.cipher.decrypt(encrypted_session),
                }
                for user_id, encrypted_session in rows
            ]

    async def remove_all_deleted_vars(self):
        await self.ensure_connection()
        async with self.conn.cursor() as cursor:
            await cursor.execute("SELECT _id FROM variabel")
            ids = await cursor.fetchall()

        for (_id,) in ids:
            data = await self._get_all_vars(_id)
            if _id in self._cache["variables"]:
                data = self._cache["variables"][_id]
                if "vars" in data and "DELETED" in data["vars"]:
                    del data["vars"]["DELETED"]
                    # Update DB
                    json_data = json.dumps(data)
                    async with self.conn.cursor() as cursor:
                        await cursor.execute(
                            "INSERT OR REPLACE INTO variabel (_id, vars) VALUES (?, ?)",
                            (_id, json_data),
                        )

        await self.conn.commit()

    async def _get_all_vars(self, user_id):
        await self.ensure_connection()
        async with self.conn.cursor() as cursor:
            await cursor.execute("SELECT vars FROM variabel WHERE _id = ?", (user_id,))
            result = await cursor.fetchone()
            if result and result[0]:
                try:
                    return json.loads(result[0])
                except:
                    return {}
            return {}

    async def export_backup(self, backup_path: str):
        await self.ensure_connection()

        if os.path.exists(backup_path):
            os.remove(backup_path)

        async with aiosqlite.connect(backup_path) as dst_db:
            await self.conn.backup(dst_db)

        return backup_path

    async def drop_userdata_table(self):
        await self.ensure_connection()
        try:
            await self.conn.execute("DROP TABLE IF EXISTS userdata")
            await self.conn.execute("VACUUM")
            await self.conn.commit()
            return True
        except Exception as e:
            self.log.error(f"Gagal hapus userdata: {e}")
            return False

    async def close(self):
        if self.conn:
            await self.conn.close()
            self.conn = None
            self.log.info("Database connection closed.")
