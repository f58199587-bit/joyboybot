import time
from collections import OrderedDict
from typing import Any, Dict, List, Tuple

from pyrogram import enums

from src.config import ctx


class BoundedDict(OrderedDict):
    def __init__(self, max_size=1000, ttl_seconds=3600):

        self.max_size = max_size
        self.ttl_seconds = ttl_seconds
        self._timestamps: Dict[Any, float] = {}
        super().__init__()

    def __setitem__(self, key, value):
        # Remove expired items
        self._cleanup_expired()

        if key in self:
            del self[key]

        elif len(self) >= self.max_size:
            oldest_key = next(iter(self))
            del self[oldest_key]
            del self._timestamps[oldest_key]

        super().__setitem__(key, value)
        self._timestamps[key] = time.time()

    def __getitem__(self, key):
        # Check if expired
        if key in self._timestamps:
            if time.time() - self._timestamps[key] > self.ttl_seconds:
                del self[key]
                raise KeyError(key)
        return super().__getitem__(key)

    def __delitem__(self, key):
        super().__delitem__(key)
        self._timestamps.pop(key, None)

    def _cleanup_expired(self):
        """Remove all expired items"""
        now = time.time()
        expired_keys = [k for k, ts in self._timestamps.items() if now - ts > self.ttl_seconds]
        for key in expired_keys:
            try:
                del self[key]
            except KeyError:
                pass

    def clear_all(self):
        """Clear all items and timestamps"""
        super().clear()
        self._timestamps.clear()

    def get_stats(self):
        """Get dictionary statistics"""
        self._cleanup_expired()
        return {
            "current_size": len(self),
            "max_size": self.max_size,
            "ttl_seconds": self.ttl_seconds,
            "memory_usage": sum(len(str(k)) + len(str(v)) for k, v in self.items()),
        }


class ChatCacheManager:
    _user_chats_cache: Dict[int, dict] = {}
    _last_refresh_time: Dict[int, float] = {}
    _CACHE_TTL = 300
    _MAX_CLIENTS = 500
    _is_initialized = False

    @classmethod
    def cleanup_old_clients(cls):
        current_time = time.time()
        expired_clients = []

        for client_id, last_refresh in cls._last_refresh_time.items():
            if current_time - last_refresh > 3600:
                expired_clients.append(client_id)

        for client_id in expired_clients:
            cls._user_chats_cache.pop(client_id, None)
            cls._last_refresh_time.pop(client_id, None)

        return len(expired_clients)

    @classmethod
    async def load_user_allchats(cls, client) -> Tuple[List[int], List[int], List[int], List[int], List[int]]:
        private = []
        group = []
        globall = []
        all_chats = []
        bots = []

        try:
            async for dialog in client.get_dialogs():
                try:
                    chat = dialog.chat
                    chat_id = chat.id
                    chat_type = chat.type
                    if chat_type == enums.ChatType.PRIVATE:
                        private.append(chat_id)
                        all_chats.append(chat_id)
                        first_name = chat.first_name or ""
                        last_name = chat.last_name or ""
                        full_name = f"{first_name} {last_name}".strip()
                        ctx.state.set(chat_id, "chat_title", full_name)
                    elif chat_type in (enums.ChatType.GROUP, enums.ChatType.SUPERGROUP):
                        group.append(chat_id)
                        globall.append(chat_id)
                        all_chats.append(chat_id)
                        ctx.state.set(chat_id, "chat_title", chat.title)
                    elif chat_type == enums.ChatType.CHANNEL:
                        globall.append(chat_id)
                    elif chat_type == enums.ChatType.BOT:
                        bots.append(chat_id)
                        all_chats.append(chat_id)
                except Exception:
                    continue
        except Exception:
            pass

        return private, group, globall, all_chats, bots

    @classmethod
    async def get_user_chats(cls, client, query: str) -> List[int]:
        client_id = client.me.id
        current_time = time.time()

        if (
            client_id in cls._user_chats_cache
            and client_id in cls._last_refresh_time
            and current_time - cls._last_refresh_time[client_id] <= cls._CACHE_TTL
        ):
            return cls._user_chats_cache[client_id].get(query, [])

        return await cls._get_user_chats_with_refresh(client, query)

    @classmethod
    async def _get_user_chats_with_refresh(cls, client, query: str) -> List[int]:
        client_id = client.me.id
        private, group, globall, all_chats, bots = await cls.load_user_allchats(client)

        cache_data = {
            "private": private,
            "group": group,
            "global": globall,
            "all": all_chats,
            "bot": bots,
        }

        cls._user_chats_cache[client_id] = cache_data
        cls._last_refresh_time[client_id] = time.time()

        return cache_data.get(query, [])

    @classmethod
    async def preload_user_data(cls, client):
        client_id = client.me.id
        if client_id not in cls._user_chats_cache:
            await cls._get_user_chats_with_refresh(client, "all")

    @classmethod
    def invalidate_user_cache(cls, client_id: int = None):
        if client_id:
            cls._user_chats_cache.pop(client_id, None)
            cls._last_refresh_time.pop(client_id, None)
        else:
            cls._user_chats_cache.clear()
            cls._last_refresh_time.clear()

    @classmethod
    def get_cache_stats(cls) -> dict:
        total_users = len(cls._user_chats_cache)
        total_chats = sum(len(data.get("all", [])) for data in cls._user_chats_cache.values())

        return {
            "cached_users": total_users,
            "total_chats_cached": total_chats,
            "cache_size": f"{(total_chats * 8) / 1024:.2f} KB",
        }
