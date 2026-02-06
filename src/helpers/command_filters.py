import asyncio
import re
from typing import List, Pattern, Union

from pyrogram import enums
from pyrogram.errors import FloodPremiumWait, FloodWait
from pyrogram.filters import create

from src.config import DEFAULT_PREFIXES, ctx, ubot_prefixes

REGISTERED_HANDLERS = []


def ubot_cmd(commands: Union[str, List[str]], case_sensitive: bool = False):
    command_re: Pattern[str] = re.compile(r"([\"'])(.*?)(?<!\\)\1|(\S+)")

    async def _filter_func(flt, client, message) -> bool:

        text: str = message.text or message.caption or ""
        if not text:
            return False

        message.command = None

        username: str = client.me.username or ""
        dynamic_prefixes: List[str] = ubot_prefixes.get(client.me.id, DEFAULT_PREFIXES)
        flags = re.UNICODE if flt.case_sensitive else re.IGNORECASE | re.UNICODE

        for prefix in dynamic_prefixes:
            if not text.startswith(prefix):
                continue

            without_prefix = text[len(prefix) :]
            if not without_prefix:
                continue

            for cmd in flt.commands:
                pattern = rf"^(?:{cmd}(?:@?{username})?)(?:\s|$)"

                if not re.match(pattern=pattern, string=without_prefix, flags=flags):
                    continue

                command_pattern_to_remove = rf"{cmd}(?:@?{username})?\s?"

                without_command = re.sub(
                    pattern=command_pattern_to_remove,
                    repl="",
                    string=without_prefix,
                    count=1,
                    flags=flags,
                )

                message.command = [cmd] + [
                    re.sub(r"\\([\"'])", r"\1", m.group(2) or m.group(3) or "")
                    for m in command_re.finditer(without_command)
                ]
                return True
        return False

    commands = commands if isinstance(commands, list) else [commands]
    processed_commands = {c if case_sensitive else c.lower() for c in commands}
    return create(func=_filter_func, name="UbotCmdFilter", commands=processed_commands, case_sensitive=case_sensitive)


async def chatbot_filter_func(_, __, message) -> bool:

    if message.text or message.caption:
        return True

    return False


async def is_me_filter_func(_, __, message):
    return bool(message.from_user and message.from_user.is_self or getattr(message, "outgoing", False))


async def sudo_filter_func(_, client, message):
    sudo_users = await ctx.db.get_list_from_var(client.me.id, "SUDOERS")
    is_user = message.from_user or message.sender_chat
    is_self = bool(message.from_user and message.from_user.is_self or getattr(message, "outgoing", False))
    return is_user.id in sudo_users or is_self


async def is_blocked_func(_, __, message):
    if message.sender_chat:
        return
    return bool(message.from_user and message.from_user.status == enums.UserStatus.LONG_AGO)


is_chatbot_trigger = create(chatbot_filter_func)
is_me = create(is_me_filter_func)
is_sudo = create(sudo_filter_func)
is_blocked = create(is_blocked_func)


class mycmd:
    @staticmethod
    def flood_handler(func):
        async def wrapper(client, *args, **kwargs):
            try:
                return await func(client, *args, **kwargs)
            except (FloodWait, FloodPremiumWait) as e:
                await asyncio.sleep(e.value)
                return await func(client, *args, **kwargs)

        return wrapper

    @staticmethod
    def __decorator(
        command: str = None,
        regex: str = None,
        filter=None,
        callback: bool = False,
        inline: bool = False,
        inline_chose: bool = False,
        scope: str = "navy",
        admins: bool = False,
        sudo: bool = True,
        private: bool = False,
        group: bool = False,
        devs: bool = False,
        owners: bool = False,
        fake_devs: bool = False,
        seller: bool = False,
        devcmd: bool = False,
        fakedevcmd: bool = False,
        multicmd: bool = False,
        is_deleted: bool = False,
        is_edited: bool = False,
        is_calls: bool = False,
    ):
        def decorator(func):
            handler_config = {
                "command": command,
                "regex": regex,
                "filter": filter,
                "callback": callback,
                "inline": inline,
                "inline_chose": inline_chose,
                "scope": scope,
                "admins": admins,
                "private": private,
                "group": group,
                "devs": devs,
                "owners": owners,
                "fake_devs": fake_devs,
                "seller": seller,
                "devcmd": devcmd,
                "fakedevcmd": fakedevcmd,
                "multicmd": multicmd,
                "is_deleted": is_deleted,
                "is_edited": is_edited,
                "is_calls": is_calls,
                "sudo": sudo,
                "module_id": func.__globals__.get("__MODULE_ID__", "unknown"),
                "is_pro": func.__globals__.get("IS_PRO", False),
                "is_basic": func.__globals__.get("IS_BASIC", False),
            }
            REGISTERED_HANDLERS.append((func, handler_config))
            return func

        return decorator

    def __new__(cls, *args, **kwargs):
        if args and callable(args[0]):
            return cls.__decorator()(*args)
        return cls.__decorator(*args, **kwargs)

    @staticmethod
    def _costum_cmd(result, scope="navy"):
        def decorator(func):
            handler_config = {
                "type": "custom",
                "result": result,
                "scope": scope,
                "module_id": func.__globals__.get("__MODULE_ID__", "unknown"),
            }
            REGISTERED_HANDLERS.append((func, handler_config))
            return func

        return decorator

    @staticmethod
    def _is_log(func):
        async def function(client, message, *args):
            logs = await ctx.db.get_var(client.me.id, "GRUPLOG")
            if not logs:
                return
            if message.chat.id != int(logs):
                return
            return await func(client, message, *args)

        return function
