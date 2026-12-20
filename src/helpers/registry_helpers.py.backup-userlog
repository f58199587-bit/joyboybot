import asyncio
import random
import traceback
from datetime import datetime
from typing import Callable, List

from pyrogram import Client, enums, errors, filters
from pyrogram.handlers import (
    DeletedMessagesHandler,
    EditedMessageHandler,
    MessageHandler,
)

from src.config import (
    BOT_ID,
    DEFAULT_PREFIXES,
    FAKE_DEVS,
    IS_JASA_PRIVATE,
    KYNAN,
    LOG_SELLER,
    OWNER_ID,
    SUDO_OWNERS,
    ctx,
    ubot_prefixes,
)
from src.logs import logger

from .command_filters import (
    REGISTERED_HANDLERS,
    is_blocked,
    is_chatbot_trigger,
    is_sudo,
    ubot_cmd,
)
from .emoji_helpers import Basic_Effect, Premium_Effect

pass_command = [
    "restart",
    "setimg",
    "referral",
    "start",
    "button",
    "id",
    "request",
    "bug",
    "setads",
    "token",
    "getubot",
    "cekubot",
    "restore",
    "backup",
    "sh",
    "shell",
    "e",
    "eval",
    "reboot",
    "update",
    "kontol",
    "close",
    "status",
    "kang",
    "unkang",
    "addprem",
    "lite",
    "basic",
    "pro",
    "addprem",
    "unprem",
    "listprem",
    "addexpired",
    "unexpired",
    "cek",
    "addseller",
    "unseller",
    "listseller",
    "broadcast",
    "setplan",
    "report",
    "addpack",
    "sewa",
    "langs",
]


class HandlerRegistry:
    @staticmethod
    def attach_handlers(client: Client):
        my_scope = "bot" if client.me.is_bot else "navy"

        for func, cfg in REGISTERED_HANDLERS:
            if cfg.get("scope") != my_scope:
                continue

            if cfg.get("inline") and cfg.get("scope") == "bot":
                HandlerRegistry._register_inline_native(client, func)
                continue

            if cfg.get("callback") and cfg.get("scope") == "bot":
                HandlerRegistry._register_callback_native(client, func)
                continue

            if cfg.get("inline_chose") and cfg.get("scope") == "bot":
                HandlerRegistry._register_chosen_native(client, func)
                continue

            wrapped_func = HandlerRegistry._wrap_handler(func, cfg)
            handlers_to_add = []

            if cfg.get("type") == "custom":
                query_map = HandlerRegistry._get_custom_filter(cfg["result"])
                if query_map:
                    handlers_to_add.append((MessageHandler(wrapped_func, query_map["query"]), query_map["group"]))

            elif cfg.get("is_deleted"):
                handlers_to_add.append((DeletedMessagesHandler(wrapped_func, filters.incoming), -1))

            elif cfg.get("is_edited"):
                final_filter = (filters.mentioned & filters.incoming & ~filters.bot & ~filters.via_bot) | (
                    filters.private & filters.incoming & ~filters.bot & ~filters.service
                )
                handlers_to_add.append((EditedMessageHandler(wrapped_func, final_filter), -1))

            elif cfg.get("command"):
                if my_scope == "navy":
                    base_filter = ubot_cmd(cfg["command"])
                    if cfg.get("sudo", True):
                        base_filter &= is_sudo
                    if cfg.get("filter"):
                        base_filter &= cfg["filter"]
                    handlers_to_add.append((MessageHandler(wrapped_func, base_filter), -2))

                    if cfg.get("devcmd") or cfg.get("multicmd"):
                        dev_filter = filters.command(cfg["command"], "^") & filters.user(KYNAN) & ~filters.me
                        if cfg.get("filter"):
                            dev_filter &= cfg["filter"]
                        handlers_to_add.append((MessageHandler(wrapped_func, dev_filter), -2))

                    if cfg.get("fakedevcmd") or cfg.get("multicmd"):
                        fakedev_filter = filters.command(cfg["command"], "c") & filters.user(FAKE_DEVS) & ~filters.me
                        if cfg.get("filter"):
                            fakedev_filter &= cfg["filter"]
                        handlers_to_add.append((MessageHandler(wrapped_func, fakedev_filter), -2))

                else:
                    base_filter = filters.command(cfg["command"])
                    if cfg.get("filter"):
                        base_filter &= cfg["filter"]
                    handlers_to_add.append((MessageHandler(wrapped_func, base_filter), -1))

            elif cfg.get("regex"):
                final_filter = filters.regex(cfg["regex"])
                if my_scope == "navy":
                    final_filter &= is_sudo

                if cfg.get("filter"):
                    final_filter &= cfg["filter"]

                handlers_to_add.append((MessageHandler(wrapped_func, final_filter), -1))

            for handler_obj, group_id in handlers_to_add:
                client.add_handler(handler_obj, group_id)

    @staticmethod
    def _register_inline_native(client, original_func):
        async def inline_wrapper(client, inline_query):
            try:
                user_id = inline_query.from_user.id
                lang_code = await ctx.db.get_var(user_id, "self_langs") or "gaul"

                def langs(key):
                    return client.get_strings(key, lang_code)

                await original_func(client, inline_query, langs)

            except Exception as e:
                print(f"❌ INLINE ERROR: {e}")
                traceback.print_exc()

        client.on_inline_query()(inline_wrapper)

    @staticmethod
    def _register_callback_native(client, original_func):

        async def callback_wrapper(client, callback_query):
            try:
                user_id = callback_query.from_user.id
                lang_code = await ctx.db.get_var(user_id, "self_langs") or "gaul"

                def langs(key):
                    return client.get_strings(key, lang_code)

                await original_func(client, callback_query, langs)

            except Exception as e:
                print(f"❌ CALLBACK ERROR: {e}")
                traceback.print_exc()

        client.on_callback_query()(callback_wrapper)

    @staticmethod
    def _register_chosen_native(client, original_func):

        async def chosen_wrapper(client, chosen_result):
            try:
                user_id = chosen_result.from_user.id
                lang_code = await ctx.db.get_var(user_id, "self_langs") or "gaul"

                def langs(key):
                    return client.get_strings(key, lang_code)

                await original_func(client, chosen_result, langs)
            except Exception as e:
                print(f"❌ CHOSEN INLINE ERROR: {e}")
                traceback.print_exc()

        client.on_chosen_inline_result()(chosen_wrapper)

    @staticmethod
    def _wrap_handler(original_func, cfg):
        async def wrapper(client, update):
            try:
                is_callback = hasattr(update, "data")
                is_inline = hasattr(update, "query")

                if is_callback:
                    user = update.from_user
                    message = update.message
                elif is_inline:
                    user = update.from_user
                    message = update
                else:
                    user = update.from_user or update.sender_chat
                    message = update

                await client.load_emoji()
                if client.me.is_bot:
                    user_id = user.id if user else client.me.id
                    data = await ctx.db.get_var(user_id, "self_langs") or "gaul"
                else:
                    data = client._client_langs.get(client.me.id, "gaul")

                def langs(key):
                    return client.get_strings(key, data)

                if isinstance(update, list):
                    for msg in update:
                        try:
                            if asyncio.iscoroutinefunction(original_func):
                                await original_func(client, msg, langs)
                            else:
                                original_func(client, msg, langs)
                        except Exception:
                            logger.error(traceback.format_exc())
                    return

                user_id_for_prefix = 0
                if getattr(update, "from_user", None):
                    user_id_for_prefix = update.from_user.id
                elif getattr(update, "outgoing", False):
                    user_id_for_prefix = client.me.id

                update.prefix = next((p for p in ubot_prefixes.get(user_id_for_prefix, DEFAULT_PREFIXES) if p), "")

                async def _respond_func(text, mode="edit", *args, **kwargs):
                    match mode:
                        case "edit":
                            return await update.edit(text, *args, **kwargs)
                        case "reply":
                            return await update.reply(text, *args, **kwargs)

                async def _edit_or_reply_(text, **kwargs):
                    try:
                        is_self_or_outgoing = bool(
                            (getattr(update, "from_user", None) and getattr(update.from_user, "is_self", False))
                            or getattr(update, "outgoing", False)
                        )
                        if is_self_or_outgoing and not getattr(update, "via_bot", None):
                            try:
                                return await update.edit(text, **kwargs)
                            except errors.MessageIdInvalid:
                                pass
                            except errors.ChatSendPlainForbidden:
                                return await update.delete()
                            except Exception:
                                if client.me.is_premium is True:
                                    effect_id = random.choice(Premium_Effect)
                                else:
                                    effect_id = random.choice(Basic_Effect)
                                if update.chat.type == enums.ChatType.PRIVATE:
                                    return await update.reply(text, effect_id=effect_id, **kwargs)
                                return await update.reply(text, **kwargs)
                        if client.me.is_premium is True:
                            effect_id = random.choice(Premium_Effect)
                        else:
                            effect_id = random.choice(Basic_Effect)
                        if update.chat.type == enums.ChatType.PRIVATE:
                            return await update.reply(text, effect_id=effect_id, **kwargs)
                        return await update.reply(text, **kwargs)
                    except (errors.ChatSendPlainForbidden, errors.UserBannedInChannel):
                        return

                update.edit_or_reply = _edit_or_reply_
                update.respond = _respond_func

                if not (is_callback or is_inline or cfg.get("type") == "custom"):
                    if not await HandlerRegistry._check_permissions(client, message, cfg, langs):
                        return

                if asyncio.iscoroutinefunction(original_func):
                    return await original_func(client, update, langs)
                else:
                    return original_func(client, update, langs)

            except (errors.FloodWait, errors.FloodPremiumWait) as e:
                await asyncio.sleep(e.value)
                return await original_func(client, update, langs)
            except errors.MessageIdInvalid:
                pass
            except errors.ChatSendPlainForbidden:
                return await message.delete()
            except errors.ChatWriteForbidden:
                return
            except Exception as e:
                if "The userbot is not in a call" in str(e):
                    return
                return await HandlerRegistry._report_error(client, update, e)

        return wrapper

    @staticmethod
    async def _check_permissions(client, message, cfg, langs):
        import pytgcalls

        user = message.from_user or message.sender_chat
        DISABLED_COMMAND = await ctx.db.get_var(BOT_ID, "DISABLED_MODULES") or []
        if hasattr(message, "command") and message.command:
            cmd = message.command[0].lower()
            if cmd in DISABLED_COMMAND:
                logger.warning(f"[SKIPPED] {client.me.id} disable: {cmd}")
                return False

        IGNORE_MODULES = await ctx.db.get_var(client.me.id, "IGNORE_MODULES") or []
        module_tag = cfg.get("module_id", "").lower()
        if module_tag in IGNORE_MODULES:
            logger.warning(f"[SKIPPED] {client.me.id} ignore: {module_tag}")
            return False

        if cfg.get("sudo"):
            sudo_users = await ctx.db.get_list_from_var(client.me.id, "SUDOERS")
            if user.id in sudo_users:
                IGNORE_SUDO = await ctx.db.get_var(client.me.id, "IGNORE_SUDO") or []
                if module_tag in IGNORE_SUDO:
                    logger.warning(f"[SKIPPED] {user.id} ignore sudo: {module_tag}")
                    return False

        plan = await ctx.db.get_var(client.me.id, "plan")
        module_is_pro = cfg.get("is_pro", False)
        module_is_basic = cfg.get("is_basic", False)

        if plan == "basic":
            if module_is_pro:
                return False
        elif plan == "lite":
            if module_is_pro or module_is_basic:
                return False

        if cfg.get("is_calls"):
            try:
                await client.group_call.start()
                return True
            except pytgcalls.exceptions.PyTgCallsAlreadyRunning:
                return True

        if cfg.get("private") and message.chat.type != enums.ChatType.PRIVATE:
            if hasattr(message, "edit_or_reply"):
                await message.edit_or_reply(text=langs("only_private").format(client.gagal))
            return False

        if cfg.get("group") and message.chat.type not in [
            enums.ChatType.FORUM,
            enums.ChatType.GROUP,
            enums.ChatType.SUPERGROUP,
        ]:
            if hasattr(message, "edit_or_reply"):
                await message.edit_or_reply(text=langs("only_groups").format(client.gagal))
            return False

        if cfg.get("devs"):
            if user.id not in KYNAN:
                return False

        if cfg.get("owners"):
            if user.id != OWNER_ID:
                return False

        if cfg.get("fake_devs"):
            if user.id not in SUDO_OWNERS:
                return False

        if cfg.get("seller"):
            reseller = await ctx.db.get_list_from_var(BOT_ID, "SELLER")
            if user.id not in reseller:
                if hasattr(message, "edit_or_reply"):
                    await message.edit_or_reply(text=langs("only_seller").format(client.gagal))
                return False

        if cfg.get("admins"):
            try:
                admin_list = await client.admin_list(message)
                if user.id not in admin_list:
                    if hasattr(message, "edit_or_reply"):
                        await message.edit_or_reply(text=langs("only_admins").format(client.gagal))
                    return False
            except Exception:
                return False

        if IS_JASA_PRIVATE:
            if user.id in KYNAN:
                return True

            expired_date = await ctx.db.get_expired_date(BOT_ID)
            if not expired_date:
                if hasattr(message, "edit_or_reply"):
                    await message.edit_or_reply(
                        text="<blockquote><b>Maaf, masa aktif Bot Sewa Private Anda sudah habis!!\n"
                        "Silahkan kontak @viinotpii untuk memperpanjang masa aktif clients.bot.</b></blockquote>"
                    )
                return False

        return True

    @staticmethod
    async def _report_error(client, update, e):
        if isinstance(update, list):
            return
        date_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        error_trace = traceback.format_exc()

        user = update.from_user or update.sender_chat
        user_id = user.id if user else "Unknown"

        if hasattr(update, "chat"):
            chat_id = update.chat.id if update.chat else "Unknown"
            chat_username = (
                f"@{update.chat.username}"
                if update.chat and hasattr(update.chat, "username") and update.chat.username
                else "Private Group"
            )
        else:
            chat_id = "N/A"
            chat_username = "N/A"

        if hasattr(update, "text"):
            command = update.text
        elif hasattr(update, "caption"):
            command = update.caption or "No caption"
        elif hasattr(update, "query"):
            command = update.query or "Inline Query"
        elif hasattr(update, "data"):
            command = f"Callback: {update.data}"
        elif hasattr(update, "command") and update.command:
            command = f"{' '.join(update.command)}"
        else:
            command = "No text available"

        error_message = (
            f"<b>Error:</b> {type(e).__name__}\n"
            f"<b>Date:</b> {date_time}\n"
            f"<b>Chat ID:</b> {chat_id}\n"
            f"<b>Chat Username:</b> {chat_username}\n"
            f"<b>User ID:</b> {user_id}\n"
            f"<b>Userbot:</b> {client.me.id} {client.me.username}\n"
            f"<b>Command/Text:</b>\n<pre language='python'><code>{command}</code></pre>\n\n"
            f"<b>Traceback:</b>\n<pre language='python'><code>{error_trace}</code></pre>"
        )

        try:
            await ctx.bot.send_message(LOG_SELLER, error_message)
        except Exception:
            pass

        logger.error(error_trace)

    @staticmethod
    def _get_custom_filter(result):
        return {
            "PMPERMIT": {
                "query": (filters.private & filters.incoming & ~filters.me & ~filters.bot & ~filters.service),
                "group": 1,
            },
            "LOGS_GROUP": {
                "query": (filters.mentioned & filters.incoming & ~filters.bot & ~filters.me)
                | (filters.private & filters.incoming & ~filters.me & ~filters.bot),
                "group": 2,
            },
            "AFK": {
                "query": ((filters.mentioned | filters.private) & ~filters.bot & ~filters.me & filters.incoming),
                "group": 3,
            },
            "REP_BLOCK": {
                "query": (filters.mentioned & ~filters.bot & ~filters.me & filters.incoming & is_blocked),
                "group": 5,
            },
            "REPLY": {"query": (filters.reply & filters.me), "group": 6},
            "ADD_ME": {"query": (filters.new_chat_members), "group": 7},
            "AUTO_APPROVE": {"query": (filters.private & filters.outgoing & filters.me & ~filters.bot), "group": 8},
            "FORCE_DEL": {"query": ((filters.incoming | filters.group) & ~filters.me), "group": 9},
            # "AUTOREPLY": {"query": (filters.mentioned & ~filters.bot & ~filters.me & filters.incoming), "group": 11},
            "AUTOREPLY": {"query": (is_chatbot_trigger & filters.incoming & ~filters.me), "group": 11},
            "UNAFK": {"query": (filters.outgoing), "group": 12},
            "OUTGOING": {
                "query": (filters.reply & filters.chat(LOG_SELLER) & ~filters.command(pass_command)),
                "group": 20,
            },
            "INCOMING": {"query": (filters.incoming & filters.private & ~filters.command(pass_command)), "group": 21},
        }.get(result)


class PyTgCallsRegistry:
    _stream_end_handlers: List[Callable] = []

    @classmethod
    def add_stream_handler(cls, handler_func: Callable):
        if handler_func not in cls._stream_end_handlers:
            cls._stream_end_handlers.append(handler_func)

    @classmethod
    def apply_handlers(cls, group_call_instance):
        from pytgcalls import filters as fl

        for handler in cls._stream_end_handlers:
            group_call_instance.on_update(fl.stream_end())(handler)


pytgcalls_registry = PyTgCallsRegistry()
