import asyncio
import importlib
import os
import re
import shutil
import tempfile
from contextlib import asynccontextmanager
from typing import List, Optional

import yaml
from pyrogram import Client, enums, errors, raw, types

from src.config import (
    AKSES_DEPLOY,
    BOT_ID,
    BOT_NAME,
    HELPABLE,
    IS_JASA_PRIVATE,
    OWNER_ID,
    SUDO_OWNERS,
    ctx,
)
from src.logs import logger
from src.modules import _PLUGINS


class BaseClient(Client):
    __module__ = "pyrogram.client"

    DEFAULT_VARS = {
        "emo_ping": "🏓",
        "emo_msg": "✉️",
        "emo_proses": "⏳",
        "emo_sukses": "✅",
        "emo_gagal": "❌",
        "emo_profil": "👤",
        "emo_owner": "⭐",
        "emo_warn": "⚠️",
        "emo_block": "⛔",
        "emo_uptime": "⏰",
        "emo_robot": "🤖",
        "emo_klip": "📎",
        "emo_net": "🌐",
        "emo_up": "⬆️",
        "emo_down": "⬇️",
        "emo_speed": "⚡️",
    }

    CUSTOM_EMOJI_IDS = {
        "emo_ping": 5258330865674494479,
        "emo_msg": 5260535596941582167,
        "emo_proses": 5427181942934088912,
        "emo_sukses": 5260416304224936047,
        "emo_gagal": 5260342697075416641,
        "emo_profil": 5258011929993026890,
        "emo_owner": 5258185631355378853,
        "emo_warn": 5260249440450520061,
        "emo_block": 5258362429389152256,
        "emo_uptime": 5258089153505009279,
        "emo_robot": 5258093637450866522,
        "emo_klip": 5260730055880876557,
        "emo_net": 5260348422266822411,
        "emo_up": 5260379144167890225,
        "emo_down": 5258514780469075716,
        "emo_speed": 5258152182150077732,
    }
    _languages = {}
    _languages_present = {}
    _client_langs = {}
    name_to_module = {}

    emo_ping = "🏓"
    emo_msg = "✉️"
    emo_proses = "⏳"
    emo_sukses = "✅"
    emo_gagal = "❌"
    emo_profil = "👤"
    emo_owner = "⭐"
    emo_warn = "⚠️"
    emo_block = "⛔"
    emo_uptime = "⏰"
    emo_robot = "🤖"
    emo_klip = "📎"
    emo_net = "🌐"
    emo_up = "⬆️"
    emo_down = "⬇️"
    emo_speed = "⚡️"

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._load_lang()
        self.group_call = None

    def load_yaml(self, file_path: str) -> dict:
        with open(file_path, encoding="utf8") as file:
            return yaml.safe_load(file)

    def get_strings(self, key: str, lang: str = "gaul"):
        try:
            return self._languages[lang][key]
        except KeyError:
            return self._languages["gaul"][key]

    def _load_lang(self):
        for filename in os.listdir(os.path.join("src/lang")):
            lang_name = filename[:-4]
            if "gaul" not in self._languages:
                self._languages["gaul"] = self.load_yaml(os.path.join("src/lang", "en.yml"))
            lang_path = os.path.join("src/lang", filename)
            self._languages[lang_name] = self.load_yaml(lang_path)
            for key in self._languages["gaul"]:
                if key not in self._languages[lang_name]:
                    self._languages[lang_name][key] = self._languages["gaul"][key]
            try:
                self._languages_present[lang_name] = self._languages[lang_name]["name"]
            except KeyError:
                print("There is an issue with the language file. Please report it.")
                raise

    def get_module_id_from_name(self, module_name, lang):
        if hasattr(self, "name_to_module") and lang in self.name_to_module:
            return self.name_to_module[lang].get(module_name)

        return None

    def _safe_rmtree(self, path):
        if os.path.isdir(path):
            shutil.rmtree(path, ignore_errors=True)

    async def delete_cache(self, message):
        try:
            await asyncio.sleep(10)
            await message.delete()
        except Exception:
            pass

    async def load_emoji(self):
        is_disable = await ctx.db.get_var(self.me.id, "status_emoji")
        if is_disable:
            for key in self.DEFAULT_VARS:
                setattr(self, key, "")
            return

        for key in self.DEFAULT_VARS:
            var = await ctx.db.get_var(self.me.id, key)

            if self.me.is_premium:
                default = self.CUSTOM_EMOJI_IDS.get(key)
                if isinstance(var, int):
                    setattr(self, key, var)
                else:
                    await ctx.db.set_var(self.me.id, key, default)
                    setattr(self, key, default)
            else:
                default = self.DEFAULT_VARS.get(key)
                if isinstance(var, str):
                    setattr(self, key, var)
                else:
                    await ctx.db.set_var(self.me.id, key, default)
                    setattr(self, key, default)

    async def get_costum_text(self):
        pong_ = await ctx.db.get_var(self.me.id, "text_ping") or "Ping"
        uptime_ = await ctx.db.get_var(self.me.id, "text_uptime") or "Uptime"
        mmg = f"<a href=tg://user?id={self.me.id}>{self.me.first_name} {self.me.last_name or ''}</a>"
        owner_ = await ctx.db.get_var(self.me.id, "text_owner") or f"Owner: {mmg}"
        ubot_ = await ctx.db.get_var(self.me.id, "text_ubot") or f"{BOT_NAME}"
        proses_ = await ctx.db.get_var(self.me.id, "text_gcast") or "Proses"
        sukses_ = await ctx.db.get_var(self.me.id, "text_sukses") or "Gcast Sukses"
        return pong_, uptime_, owner_, ubot_, proses_, sukses_

    async def reset_emoji(self):
        if self.me.is_premium:
            for key, default in self.CUSTOM_EMOJI_IDS.items():
                await ctx.db.set_var(self.me.id, key, default)
                setattr(self, key, default)
        else:
            for key, default in self.DEFAULT_VARS.items():
                await ctx.db.set_var(self.me.id, key, default)
                setattr(self, key, default)
        return f"Emoji sudah di reset ke default untuk: {self.me.mention}."

    def _format_emoji(self, var, fallback_emoji):
        return f"<emoji id={var}>{fallback_emoji}</emoji> " if isinstance(var, int) else var

    async def add_reseller(self):
        for user in SUDO_OWNERS:
            if user not in await ctx.db.get_list_from_var(BOT_ID, "SELLER"):
                await ctx.db.add_to_var(BOT_ID, "SELLER", user)
        if OWNER_ID not in await ctx.db.get_list_from_var(BOT_ID, "SELLER"):
            await ctx.db.add_to_var(BOT_ID, "SELLER", OWNER_ID)
        for user in await ctx.db.get_list_from_var(BOT_ID, "SELLER"):
            if user not in AKSES_DEPLOY:
                AKSES_DEPLOY.append(user)
        for u in await ctx.db.get_list_from_var(BOT_ID, "SELLER"):
            if not await ctx.db.get_var(u, "plan"):
                await ctx.db.set_var(u, "plan", "is_pro")

    @asynccontextmanager
    async def temp_dir(self):
        temp_dir_path = tempfile.mkdtemp()
        try:
            yield temp_dir_path
        finally:
            loop = asyncio.get_running_loop()
            await loop.run_in_executor(None, self._safe_rmtree, temp_dir_path)

    def extract_type_and_text(self, message):
        args = message.text.split(None, 2)
        if len(args) < 2:
            return None, None

        type = args[1]
        msg = message.reply_to_message.text if message.reply_to_message else args[2] if len(args) > 2 else None
        return type, msg

    async def get_privileges(self, chat_id: int, user_id: int):
        member = await self.get_chat_member(chat_id, user_id)
        privileges = member.privileges
        return privileges

    async def parse_topic(self, chat_id: int):
        data_forum = []
        title = (await self.get_chat(chat_id)).title
        async for topic in self.get_forum_topics(chat_id):
            data_forum.append({"gaul": topic.id, "title": topic.title})
        return title, data_forum

    async def _cleanup_files(self, files: List[str]):
        for file_path in files:
            try:
                if file_path and os.path.exists(file_path):
                    os.remove(file_path)
            except Exception as e:
                logger.warning(f"Failed to cleanup file {file_path}: {str(e)}")

    async def get_call(self, chat_id: int) -> Optional[raw.types.InputGroupCall]:
        try:
            chat = await self.resolve_peer(chat_id)
        except (errors.PeerIdInvalid, errors.ChannelInvalid):
            return None

        if isinstance(chat, raw.types.InputPeerChannel):
            full_chat = await self.invoke(
                raw.functions.channels.GetFullChannel(
                    channel=raw.types.InputChannel(channel_id=chat.channel_id, access_hash=chat.access_hash)
                )
            )
        else:
            full_chat = await self.invoke(raw.functions.messages.GetFullChat(chat_id=chat_id))

        input_call = full_chat.full_chat.call

        if input_call is not None:
            call_details = await self.invoke(raw.functions.phone.GetGroupCall(call=input_call, limit=-1))
            call = call_details.call

            if call is not None and call.schedule_date is not None:
                return None

            return call

        return None

    async def admin_list(self, message):
        return [
            member.user.id
            async for member in message._client.get_chat_members(
                message.chat.id, filter=enums.ChatMembersFilter.ADMINISTRATORS
            )
        ]

    async def get_chat_id(self, query):

        return await ctx.cache_chats.get_user_chats(self, query)

    async def _get_chat_id(self, query):
        chat_types = {
            "global": [
                enums.ChatType.CHANNEL,
                enums.ChatType.GROUP,
                enums.ChatType.SUPERGROUP,
            ],
            "all": [
                enums.ChatType.GROUP,
                enums.ChatType.SUPERGROUP,
                enums.ChatType.PRIVATE,
            ],
            "group": [enums.ChatType.GROUP, enums.ChatType.SUPERGROUP],
            "bot": [enums.ChatType.BOT],
            "usbot": [enums.ChatType.PRIVATE, enums.ChatType.BOT],
            "private": [enums.ChatType.PRIVATE],
            "channel": [enums.ChatType.CHANNEL],
        }

        if query not in chat_types:
            return []

        valid_chat_types = chat_types[query]
        chat_ids = []

        try:
            async for dialog in self.get_dialogs():
                try:
                    chat = dialog.chat
                    if chat and chat.type in valid_chat_types:
                        chat_ids.append(chat.id)
                except Exception:
                    continue
        except Exception:
            pass

        return chat_ids

    def new_arg(self, message):
        if message.reply_to_message and len(message.command) < 3:
            msg = message.reply_to_message.text or message.reply_to_message.caption
            if not msg:
                return ""
            msg = msg.encode().decode("UTF-8")
            msg = msg.replace(" ", "", 2) if msg[2] == " " else msg
            return msg
        elif len(message.command) > 2:
            return " ".join(message.command[2:])
        else:
            return ""

    def extract_type_and_msg(self, message, is_reply_text=False):
        args = message.text.split(None, 2)

        if len(args) < 2:
            return None, None

        type = args[1]

        if is_reply_text:
            msg = message.reply_to_message.text if message.reply_to_message else args[2] if len(args) > 2 else None
        else:
            msg = message.reply_to_message if message.reply_to_message else args[2] if len(args) > 2 else None

        return type, msg

    async def get_translate(self):
        data = await ctx.db.get_var(self.me.id, "_translate")
        if data:
            return data
        return "id"

    def get_message(self, message):
        if message.reply_to_message:
            return message.reply_to_message
        elif len(message.command) > 1:
            return " ".join(message.command[1:])
        return ""

    def extract_links(self, text: str):
        return re.findall(r"(https?://[^\s]+)", text)

    def get_name(self, message):
        if message.reply_to_message:
            if message.reply_to_message.sender_chat:
                return None
            first_name = message.reply_to_message.from_user.first_name or ""
            last_name = message.reply_to_message.from_user.last_name or ""
            full_name = f"{first_name} {last_name}".strip()
            return full_name if full_name else None
        else:
            input_text = message.text.split(None, 1)
            if len(input_text) <= 1:
                first_name = message.from_user.first_name or ""
                last_name = message.from_user.last_name or ""
                full_name = f"{first_name} {last_name}".strip()
                return full_name if full_name else None
            return input_text[1].strip()

    def get_arg(self, message):
        if message.reply_to_message and len(message.command) < 2:
            msg = message.reply_to_message.text or message.reply_to_message.caption
            if not msg:
                return ""
            msg = msg.encode().decode("UTF-8")
            msg = msg.replace(" ", "", 1) if msg[1] == " " else msg
            return msg
        elif len(message.command) > 1:
            return " ".join(message.command[1:])
        else:
            return ""

    def get_text(self, message):
        try:
            if message.reply_to_message:
                if len(message.command) < 2:
                    text = (
                        message.reply_to_message.text
                        or message.reply_to_message.caption
                        or message.text.split(None, 1)[1]
                    )
                else:
                    text = (
                        (message.reply_to_message.text or message.reply_to_message.caption or "")
                        + "\n\n"
                        + message.text.split(None, 1)[1]
                    )
            else:
                if len(message.command) < 2:
                    text = ""
                else:
                    text = message.text.split(None, 1)[1]
            return text
        except IndexError:
            return None

    async def extract_userid(self, message, text):
        def is_int(text):
            try:
                int(text)
            except ValueError:
                return False
            return True

        text = text.strip()

        if is_int(text):
            return int(text)

        try:
            entities = message.entities
            app = message._client
            entity = entities[1 if message.text.startswith("/") else 0]
            if entity.type == enums.MessageEntityType.MENTION:
                try:
                    return (await app.get_users(text)).id
                except (errors.UsernameNotOccupied, errors.UsernameInvalid):
                    return None
            if entity.type == enums.MessageEntityType.TEXT_MENTION:
                return entity.user.id
        except (AttributeError, IndexError, ValueError):
            return None

    async def extract_user_and_reason(self, message, sender_chat=False):
        args = message.text.strip().split()
        text = message.text
        user = None
        reason = None
        if message.reply_to_message:
            reply = message.reply_to_message
            if not reply.from_user:
                if reply.sender_chat and reply.sender_chat != message.chat.id and sender_chat:
                    id_ = reply.sender_chat.id
                else:
                    return None, None
            else:
                id_ = reply.from_user.id

            if len(args) < 2:
                reason = None
            else:
                reason = text.split(None, 1)[1]
            return id_, reason

        if len(args) == 2:
            user = text.split(None, 1)[1]
            return await self.extract_userid(message, user), None

        if len(args) > 2:
            user, reason = text.split(None, 2)[1:]
            return await self.extract_userid(message, user), reason

        return user, reason

    async def extract_user(self, message):
        return (await self.extract_user_and_reason(message))[0]

    async def setup_bot(self):
        await self.load_emoji()
        self.id = self.me.id
        self.fullname = f"{self.me.first_name} {self.me.last_name or ''}"
        self.username = self.me.username
        self.mention = self.me.mention
        user_cmd = [
            types.BotCommand("start", "Start the bot."),
            types.BotCommand("langs", "Change language."),
            types.BotCommand("bug", "Report a bug."),
            types.BotCommand("request", "Feature request."),
            types.BotCommand("restart", "Restart your userbot."),
        ]
        await self.set_bot_commands(user_cmd, scope=types.BotCommandScopeAllPrivateChats())
        if IS_JASA_PRIVATE:
            owner_cmd = [
                types.BotCommand("addprem", "Berikan akses deploy."),
                types.BotCommand("addseller", "Berikan akses seller."),
                types.BotCommand("unseller", "Hapus akses seller."),
                types.BotCommand("listseller", "Cek daftar seller."),
                types.BotCommand("cekubot", "Lihat pengguna bot."),
            ]
            try:
                await self.set_bot_commands(
                    user_cmd + owner_cmd,
                    scope=types.BotCommandScopeChat(chat_id=OWNER_ID),
                )
            except Exception:
                pass
        available_langs = ["en", "id", "ja", "ru", "hi", "gaul", "toxic", "ar", "jw", "maluku"]
        for lang in available_langs:
            self.name_to_module[lang] = {}
        for modul in _PLUGINS:
            imported_module = importlib.import_module(f"src.modules.{modul}")
            module_id = getattr(imported_module, "__MODULE_ID__", None)
            is_pro_plugin = getattr(imported_module, "IS_PRO", False)
            is_basic_plugin = getattr(imported_module, "IS_BASIC", False)
            if module_id:
                module_strings = {}
                for lang in available_langs:
                    strings = self.get_strings("modules", lang)[module_id]
                    module_strings[lang] = {
                        "category": strings["category"],
                        "name": strings["name"],
                        "help": strings["help"],
                    }
                    self.name_to_module[lang][strings["name"]] = module_id

                HELPABLE[module_id] = {
                    "strings": module_strings,
                    "module": imported_module,
                    "is_pro": is_pro_plugin,
                    "is_basic": is_basic_plugin,
                }
        logger.info(f"🔥 {self.username} Bot Started 🔥")

    @property
    def ping(self):
        return self._format_emoji(self.emo_ping, "🏓")

    @property
    def msg(self):
        return self._format_emoji(self.emo_msg, "✉️")

    @property
    def proses(self):
        return self._format_emoji(self.emo_proses, "⏳")

    @property
    def sukses(self):
        return self._format_emoji(self.emo_sukses, "✅")

    @property
    def gagal(self):
        return self._format_emoji(self.emo_gagal, "❌")

    @property
    def profil(self):
        return self._format_emoji(self.emo_profil, "👤")

    @property
    def owner(self):
        return self._format_emoji(self.emo_owner, "⭐")

    @property
    def warn(self):
        return self._format_emoji(self.emo_warn, "⚠️")

    @property
    def block(self):
        return self._format_emoji(self.emo_block, "⛔")

    @property
    def uptime(self):
        return self._format_emoji(self.emo_uptime, "⏰")

    @property
    def robot(self):
        return self._format_emoji(self.emo_robot, "⚙️")

    @property
    def klip(self):
        return self._format_emoji(self.emo_klip, "📎")

    @property
    def net(self):
        return self._format_emoji(self.emo_net, "🌐")

    @property
    def up(self):
        return self._format_emoji(self.emo_up, "⬆️")

    @property
    def down(self):
        return self._format_emoji(self.emo_down, "⬇️")

    @property
    def speed(self):
        return self._format_emoji(self.emo_speed, "⚡️")
