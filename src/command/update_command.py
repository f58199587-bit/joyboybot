import ast
import asyncio
import contextlib
import gc
import html
import inspect
import io
import json
import os
import re
import shutil
import subprocess
import tempfile
import traceback
import zipfile
from datetime import UTC, datetime, timedelta
from inspect import getmembers
from time import perf_counter
from typing import List, Optional
from uuid import uuid4

import pyrogram
import pyrogram.enums
import pyrogram.errors
import pyrogram.helpers
import pyrogram.raw
import pyrogram.types
import pyrogram.utils

import src.config as config
import src.helpers as helpersdb
from src.config import BOT_ID, BOT_NAME, KYNAN, SUDO_OWNERS, WaktuJakarta, ctx
from src.database import DB_PATH
from src.logs import logger

helpers_vars = {name: obj for name, obj in getmembers(helpersdb) if not name.startswith("__")}

# source https://github.com/DeltaUniverse/selfbot/tree/staging/selfbot/utils


async def shell(cmd: str) -> str:
    proc = await asyncio.create_subprocess_shell(cmd, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
    try:
        stdout, stderr = await proc.communicate()
        return (stdout + stderr).decode()
    finally:
        try:
            if not proc.returncode:
                proc.terminate()
        except ProcessLookupError:
            pass
        else:
            await proc.wait()


async def aexec(code: str, kwargs: dict = {}) -> object:
    body = ast.parse(code, "exec").body
    if body and isinstance(body[-1], ast.Expr):
        body[-1] = ast.Return(value=body[-1].value)

    name = "aexec"
    node = ast.Module(
        body=[
            ast.AsyncFunctionDef(
                name=name,
                args=ast.arguments(
                    posonlyargs=[],
                    args=[ast.arg(arg=key) for key in kwargs],
                    vararg=None,
                    kwonlyargs=[],
                    kw_defaults=[],
                    kwarg=None,
                    defaults=[],
                ),
                body=body,
                decorator_list=[],
                returns=None,
                type_params=[],
            )
        ],
        type_ignores=[],
    )
    ast.fix_missing_locations(node)
    temp = {}
    exec(compile(node, "<string>", "exec"), temp)
    func = await temp[name](*kwargs.values())
    return await func if inspect.iscoroutine(func) else func


def show_function(filepath: str, func_name: str) -> dict:

    with open(filepath, "r", encoding="utf-8") as f:
        source_code = f.read()

    tree = ast.parse(source_code)

    for node in ast.walk(tree):
        if isinstance(node, (ast.AsyncFunctionDef, ast.FunctionDef)):
            if node.name == func_name:
                start_line = node.lineno - 1
                end_line = node.end_lineno

                lines = source_code.split("\n")
                func_code = "\n".join(lines[start_line:end_line])

                return {
                    "code": func_code,
                    "start": start_line + 1,
                    "end": end_line,
                    "total_lines": end_line - start_line,
                    "is_async": isinstance(node, ast.AsyncFunctionDef),
                    "name": func_name,
                    "file": filepath,
                }

    return None


def list_functions(filepath: str, pattern: str = None) -> list:

    with open(filepath, "r", encoding="utf-8") as f:
        source_code = f.read()

    tree = ast.parse(source_code)
    functions = []

    for node in ast.walk(tree):
        if isinstance(node, (ast.AsyncFunctionDef, ast.FunctionDef)):
            if pattern is None or re.search(pattern, node.name, re.IGNORECASE):
                functions.append(
                    {
                        "name": node.name,
                        "line": node.lineno,
                        "is_async": isinstance(node, ast.AsyncFunctionDef),
                        "args": [arg.arg for arg in node.args.args],
                    }
                )

    return functions


def get_file_stats(filepath: str) -> dict:

    with open(filepath, "r", encoding="utf-8") as f:
        source_code = f.read()

    tree = ast.parse(source_code)

    stats = {
        "total_lines": len(source_code.split("\n")),
        "functions": 0,
        "async_functions": 0,
        "classes": 0,
        "imports": 0,
        "decorators": 0,
    }

    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef):
            stats["functions"] += 1
            stats["decorators"] += len(node.decorator_list)
        elif isinstance(node, ast.AsyncFunctionDef):
            stats["async_functions"] += 1
            stats["decorators"] += len(node.decorator_list)
        elif isinstance(node, ast.ClassDef):
            stats["classes"] += 1
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            stats["imports"] += 1

    return stats


def show_imports(filepath: str) -> list:

    with open(filepath, "r", encoding="utf-8") as f:
        source_code = f.read()

    tree = ast.parse(source_code)
    imports = []

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.append({"type": "import", "module": alias.name, "alias": alias.asname, "line": node.lineno})
        elif isinstance(node, ast.ImportFrom):
            for alias in node.names:
                imports.append(
                    {
                        "type": "from",
                        "module": node.module,
                        "name": alias.name,
                        "alias": alias.asname,
                        "line": node.lineno,
                    }
                )

    return imports


def find_function_calls(filepath: str, func_name: str) -> list:

    with open(filepath, "r", encoding="utf-8") as f:
        source_code = f.read()

    tree = ast.parse(source_code)
    calls = []

    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id == func_name:
                calls.append({"line": node.lineno, "type": "direct"})
            elif isinstance(node.func, ast.Attribute) and node.func.attr == func_name:
                calls.append({"line": node.lineno, "type": "method"})

    return calls


def fmtsec(sec: object, part: int = 3, human: bool = False) -> str:
    if isinstance(sec, timedelta):
        delta = sec
    elif isinstance(sec, datetime):
        delta = datetime.now(UTC) - sec.astimezone(UTC)
    elif isinstance(sec, (float, int)):
        delta = timedelta(seconds=sec)
    else:
        raise TypeError

    total = int(delta.total_seconds())
    micro = delta.microseconds
    units = (
        ("Week", 60**2 * 24 * 7),
        ("Day", 60**2 * 24),
        ("Hour", 60**2),
        ("Minute", 60),
        ("Second", 1),
    )
    parts = []
    for unit, second in units:
        value, total = divmod(total, second)
        if value:
            parts.append(f"{value} {unit}{'' if value == 1 else 's'}")

        if len(parts) >= part:
            break

    if len(parts) < part and not human:
        ms, us = divmod(micro, 1000)
        if ms:
            parts.append(f"{ms} ms")

        if us and len(parts) < part:
            parts.append(f"{us} µs")

    return ", ".join(parts) if parts else "-"


def format_exception(exp: BaseException, tb: Optional[List[traceback.FrameSummary]] = None) -> str:
    """Formats an exception traceback as a string, similar to the Python interpreter."""

    if tb is None:
        tb = traceback.extract_tb(exp.__traceback__)

    # Replace absolute paths with relative paths
    cwd = os.getcwd()
    for frame in tb:
        if cwd in frame.filename:
            frame.filename = os.path.relpath(frame.filename)

    stack = "".join(traceback.format_list(tb))
    msg = str(exp)
    if msg:
        msg = f": {msg}"

    return f"Traceback (most recent call last):\n{stack}{type(exp).__name__}{msg}"


async def send_ubot_1(client, message, _):
    user = message.from_user if message.from_user else message.sender_chat
    if user.id not in KYNAN:
        return
    return await client.send_message(
        message.from_user.id,
        await helpersdb.MessageHelpers.userbot_list(0),
        reply_markup=helpersdb.ButtonUtils.account_list(0),
    )


async def send_ubot_2(client, message, _):
    user = message.from_user if message.from_user else message.sender_chat
    if user.id not in SUDO_OWNERS:
        return
    return await client.send_message(
        message.from_user.id,
        await helpersdb.MessageHelpers.userbot_list(0),
        reply_markup=helpersdb.ButtonUtils.account_list(0),
    )


async def restore(client, message, langs):
    user = message.from_user if message.from_user else message.sender_chat
    if user.id not in KYNAN:
        return

    reply = message.reply_to_message
    if not reply or not reply.document:
        return await message.edit_or_reply(langs("reply_db").format(client.gagal))

    msg = await message.reply("🔄 **Sedang memulihkan database...**")

    try:
        file_name = reply.document.file_name
        temp_download = await client.download_media(reply.document)

        await ctx.db.close()

        target_db = None

        if file_name.endswith(".zip"):
            extract_path = "./extracted_temp"
            if os.path.exists(extract_path):
                shutil.rmtree(extract_path)
            os.makedirs(extract_path, exist_ok=True)

            with zipfile.ZipFile(temp_download, "r") as zip_ref:
                zip_ref.extractall(extract_path)

            for root, dirs, files in os.walk(extract_path):
                for file in files:
                    if file.endswith(".db"):
                        target_db = os.path.join(root, file)
                        break

            os.remove(temp_download)

        elif file_name.endswith(".db"):
            target_db = temp_download

        if not target_db:
            await msg.edit("❌ **Gagal:** Tidak ditemukan file database yang valid.")
            await ctx.db.connect()
            return

        if os.path.exists(DB_PATH):
            os.remove(DB_PATH)

        if os.path.exists(f"{DB_PATH}-wal"):
            os.remove(f"{DB_PATH}-wal")
        if os.path.exists(f"{DB_PATH}-shm"):
            os.remove(f"{DB_PATH}-shm")

        shutil.move(target_db, DB_PATH)

        if os.path.exists("./extracted_temp"):
            shutil.rmtree("./extracted_temp")

        await msg.edit("✅ **Database berhasil dipulihkan!**\n🔄 *Merestart bot untuk memuat data baru...*")

        await helpersdb.restart_process()

    except Exception as e:
        logger.error(traceback.format_exc())
        try:
            await ctx.db.connect()
        except Exception:
            pass
        return await msg.edit(f"❌ **Error saat restore:**\n`{e}`")


async def backup(client, message, langs):
    user = message.from_user if message.from_user else message.sender_chat
    if user.id not in KYNAN:
        return

    msg = await message.reply("🔄 **Sedang memproses backup database (WAL Mode)...**")

    try:
        now = datetime.now(WaktuJakarta)
        timestamp = now.strftime("%Y-%m-%d_%H-%M")

        temp_db_name = f"backup_temp_{timestamp}.db"
        zip_filename = f"{BOT_NAME}_{timestamp}.zip"

        await ctx.db.export_backup(temp_db_name)

        with zipfile.ZipFile(zip_filename, "w", zipfile.ZIP_DEFLATED) as zipf:
            zipf.write(temp_db_name, DB_PATH)

            if os.path.exists(".env"):
                zipf.write(".env", ".env")

        caption = (
            f"📦 **Backup Database {BOT_NAME}**\n"
            f"📅 Tanggal: {now.strftime('%d %B %Y')}\n"
            f"🕒 Jam: {now.strftime('%H:%M')}\n"
            f"🛡️ Mode: **Safe Backup (WAL Merged)**"
        )

        await message.reply_document(zip_filename, caption=caption)
        await msg.delete()

    except Exception as e:
        await msg.edit(f"❌ **Gagal Backup:**\n`{e}`")

    finally:
        if os.path.exists(temp_db_name):
            os.remove(temp_db_name)
        if os.path.exists(zip_filename):
            os.remove(zip_filename)


async def cb_shell(client, message, langs):
    user = message.from_user if message.from_user else message.sender_chat
    if user.id not in KYNAN:
        return
    if len(message.command) < 2:
        return await message.edit_or_reply("Noob!!")
    cmd_text = message.text.split(maxsplit=1)[1]
    proses = await message.edit_or_reply(langs("shell_execute").format(client.proses, cmd_text))
    text = f"<code>{cmd_text}</code>\n\n"
    start_time = perf_counter()

    try:
        stdout, stderr = await helpersdb.Tools.bash(cmd_text)
    except TimeoutError:
        text += langs("execute_timeout")
        await proses.delete()
        return await message.edit_or_reply(text)
    finally:
        duration = perf_counter() - start_time
    if cmd_text.startswith("cat "):
        filepath = cmd_text.split("cat ", 1)[1].strip()
        output_filename = os.path.basename(filepath)
    else:
        output_filename = f"{cmd_text}.txt"
    if len(stdout) > 4096:
        await proses.edit(langs("proses_msg").format(client.proses))
        with open(output_filename, "w") as file:
            file.write(stdout)

        await message.reply_document(
            output_filename,
            caption=langs("execute_sukses").format(client.sukses, f"{duration:.2f}"),
        )
        os.remove(output_filename)
        return await proses.delete()
    else:
        text += f"<blockquote expandable><code>{stdout}</code></blockquote>"

        if stderr:
            text += f"<blockquote expandable>{stderr}</blockquote>"
        text += langs("execute_sukses").format(client.sukses, f"{duration:.2f}")
        return await proses.edit(text)


async def _send_as_bot(client, message, code, out, final_output, status_message, langs):
    if len(final_output) > 4096:
        with io.BytesIO(str.encode(out)) as out_file:
            out_file.name = f"{BOT_NAME}.txt"
            if client.me.is_bot:
                await message.reply_document(
                    document=out_file,
                    caption=f"<code>{out[:756]}</code>",
                    disable_notification=True,
                    reply_markup=pyrogram.helpers.ikb([[(langs("btn_close"), "buttonclose")]]),
                    quote=True,
                )
                return await status_message.delete()
    await message.edit_or_reply(
        final_output,
        parse_mode=pyrogram.enums.ParseMode.HTML,
        reply_markup=pyrogram.helpers.ikb([[(langs("btn_close"), "buttonclose")]]),
        quote=True,
    )
    return await status_message.delete()


async def _send_as_user(client, message, langs):
    uniq = str(uuid4())
    code_text = message.text
    if re.match(r"^e\s", code_text):
        try:
            code_text = code_text.split(maxsplit=1)[1]

        except IndexError:
            return
    if code_text.endswith("#"):
        code_text = code_text[:-1].strip()
    await message.edit(code_text)
    state_inline = {"code": code_text, "idm": id(message)}
    ctx.state.set(uniq.split("-")[0], uniq.split("-")[0], state_inline)
    try:
        await helpersdb.ButtonUtils.send_inline_bot_result(
            message,
            message.chat.id,
            ctx.bot.me.username,
            f"eval {uniq.split('-')[0]}",
        )
    except Exception as e:
        return await message.edit_or_reply(langs("error").format(client.gagal, str(e)))


async def cmd_eval(client, message, langs):
    import pytgcalls

    if getattr(message, "command") and len(message.command) < 2:
        return
    if not client.me.is_bot:
        return await _send_as_user(client, message, langs)
    status_message = await message.edit_or_reply(langs("eval_execute").format(client.proses), quote=True)
    code = message.text.split(maxsplit=1)[1]
    out_buf = io.StringIO()

    def _print(*args, **kwargs):
        if "file" not in kwargs:
            kwargs["file"] = out_buf
        return print(*args, **kwargs)

    def _help(*args, **kwargs):
        with contextlib.redirect_stdout(out_buf):
            help(*args, **kwargs)

    eval_vars = {
        # PARAMETERS
        "c": client,
        "ctx": ctx,
        "bot": ctx.bot,
        "client": client,
        "m": message,
        "message": message,
        "u": (message.reply_to_message or message).from_user,
        "r": message.reply_to_message,
        "reply": message.reply_to_message,
        "chat": message.chat,
        "chat_id": message.chat.id,
        "out_buf": out_buf,
        # PYROGRAM
        "asyncio": asyncio,
        "pyrogram": pyrogram,
        "raw": pyrogram.raw,
        "enums": pyrogram.enums,
        "types": pyrogram.types,
        "errors": pyrogram.errors,
        "utils": pyrogram.utils,
        "calls": pytgcalls,
        "config": config,
        "langs": langs,
        "ikb": pyrogram.helpers.ikb,
        "kb": pyrogram.helpers.kb,
        "shell": shell,
        "unpack": helpersdb.unpackInlineMessage,
        "inspect": inspect,
        "io": io,
        "re": re,
        "print": _print,
        "help": _help,
    }
    eval_vars.update(helpers_vars)

    if not client.me.is_bot:
        eval_vars.update({"call_py": client.group_call})

    before = datetime.now(UTC)
    prefix = ""

    try:
        result = await aexec(code, eval_vars)
        out = out_buf.getvalue()

        if not out or result is not None:
            out = str(result) if result is not None else out

    except Exception as e:
        first_snip_idx = -1
        tb = traceback.extract_tb(e.__traceback__)
        for i, frame in enumerate(tb):
            if frame.filename == "<string>" or frame.filename.endswith("ast.py"):
                first_snip_idx = i
                break

        stripped_tb = tb[first_snip_idx:] if first_snip_idx >= 0 else tb
        formatted_tb = format_exception(e, tb=stripped_tb)
        prefix = "⚠️ Error while executing snippet\n\n"
        out = formatted_tb

    elapsed = fmtsec(before)

    if out.endswith("\n"):
        out = out[:-1]

    final_output = langs("eval_sukses").format(client.sukses, prefix, html.escape(code), html.escape(out), elapsed)

    try:
        return await _send_as_bot(client, message, code, out, final_output, status_message, langs)
    except Exception:
        print(traceback.format_exc())


async def send_large_output(message, output):
    with io.BytesIO(str.encode(str(output))) as out_file:
        out_file.name = "update.txt"
        await message.reply_document(document=out_file)


async def update_kode_all(client, message, langs):
    out = subprocess.check_output(["git", "pull"]).decode("UTF-8")
    if "Already up to date." in str(out):
        return await message.edit_or_reply(f"<blockquote expandable>{out}</blockquote>")
    elif int(len(str(out))) > 4096:
        await send_large_output(message, out)
    else:
        await message.edit_or_reply(
            langs("update_restart").format(out),
        )
    await helpersdb.restart_process()


async def cb_gitpull2(client, message, langs):
    try:
        if message.command[0] == "update":
            return await update_kode_all(client, message, langs)
        elif message.command[0] == "reboot":
            await message.edit_or_reply(
                langs("restart"),
            )
            await helpersdb.restart_process()
    except Exception:
        print(traceback.format_exc())


async def copymsg_bot(client, message, langs):
    proses = await message.edit_or_reply(langs("proses_msg").format(client.proses))
    try:
        link = message.text.split()[1]
        if len(message.command) < 2:
            return await message.edit_or_reply(f"<b><code>{message.text.split()[0]}</code> [link]</b>")
        if link.startswith(("https", "t.me")):
            msg_id = int(link.split("/")[-1])
            if "t.me/c/" in link:
                chat = int("-100" + str(link.split("/")[-2]))
            else:
                chat = str(link.split("/")[-2])
            try:
                get_msg = await client.get_messages(chat, msg_id)
                try:
                    await get_msg.copy(message.chat.id)
                except Exception:
                    return await helpersdb.Tools.download_media(get_msg, client, proses, message)
            except Exception as er:
                return await message.edit_or_reply(str(er))
        else:
            return await message.edit_or_reply("Link tidak valid.")
    except Exception as er:
        return await message.edit_or_reply(str(er))


async def dne_plugins(client, message, langs):
    data_module = await ctx.db.get_var(BOT_ID, "DISABLED_MODULES") or []
    if message.command[0] == "disable":
        if len(message.command) < 2:
            return await message.edit_or_reply("**Please give name for disable**")
        name = message.text.split(None, 1)[1]
        if name.lower() in data_module:
            return await message.edit_or_reply(f"**Command {name} already disabled**")
        data_module.append(name.lower())
        await ctx.db.set_var(BOT_ID, "DISABLED_MODULES", data_module)
        return await message.edit_or_reply(f"**Disabled commands: `{name}`.**")
    elif message.command[0] == "enable":
        if len(message.command) < 2:
            return await message.edit_or_reply("**Please give plugins name for enable**")
        name = message.text.split(None, 1)[1]
        if name.lower() not in data_module:
            return await message.edit_or_reply(f"**Command {name} already enable**")
        data_module.remove(name.lower())
        await ctx.db.set_var(BOT_ID, "DISABLED_MODULES", data_module)
        return await message.edit_or_reply(f"**Enabled commands: `{name}`.**")

    elif message.command[0] == "disabled":
        if len(data_module) == 0:
            return await message.edit_or_reply("**You dont have disabled commands.**")
        msg = "**List disabled plugins:**\n\n"
        for count, name in enumerate(data_module, 1):
            msg += f"**{count}**. `{name}`\n"
        return await message.edit_or_reply(msg)


def resolve_attr(obj, path):
    for part in re.findall(r"\w+|\[\d+\]", path):
        if part.startswith("["):
            obj = obj[int(part[1:-1])]
        else:
            obj = getattr(obj, part)
    return obj


def serialize(obj, raw=False):
    if obj is None:
        return None
    if isinstance(obj, (str, int, float, bool)):
        return obj
    if isinstance(obj, list):
        return [serialize(i, raw) for i in obj]
    if isinstance(obj, dict):
        return {k: serialize(v, raw) for k, v in obj.items()}
    if hasattr(obj, "__dict__"):
        data = {"_": obj.__class__.__name__}
        for k, v in obj.__dict__.items():
            if not raw and k.startswith("_"):
                continue
            if callable(v):
                continue
            data[k] = serialize(v, raw)
        return data
    return str(obj)


def dump(obj, path="", mode=None):
    target = obj
    if path:
        try:
            target = resolve_attr(obj, path.lstrip("."))
        except Exception as e:
            return f"Error resolving path '{path}': {e}"

    if mode == "type":
        return f"Type: {type(target).__name__}"

    if mode == "len":
        try:
            length = len(target)
            return f"Length: {length}"
        except TypeError:
            return "Length: N/A (object has no length)"

    raw_mode = mode == "raw"

    try:
        data = serialize(target, raw_mode)
    except Exception as e:
        return f"Dump failed: {e}"

    if mode == "keys" and isinstance(data, dict):
        data = list(data.keys())

    try:
        text = json.dumps(data, indent=2, ensure_ascii=False, default=str)
    except Exception as e:
        text = str(data)

    if mode == "file":
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False, encoding="utf-8") as f:
            f.write(text)
            return f.name

    return text


async def _run_inline_eval(client, code, event, task_id, langs):
    import pytgcalls

    out_buf = io.StringIO()
    out = ""

    def _print(*args, **kwargs):
        if "file" not in kwargs:
            kwargs["file"] = out_buf
        return print(*args, **kwargs)

    def _help(*args, **kwargs):
        with contextlib.redirect_stdout(out_buf):
            help(*args, **kwargs)

    userbot = ctx.session.get_session(event.from_user.id)
    data_inline = ctx.state.get(f"eval {task_id}", f"eval {task_id}")
    getids = int(data_inline["idm"])

    eval_vars = {
        # PARAMETERS
        "ctx": ctx,
        "bot": ctx.bot,
        "event": event,
        "out_buf": out_buf,
        # PYROGRAM
        "asyncio": asyncio,
        "pyrogram": pyrogram,
        "raw": pyrogram.raw,
        "enums": pyrogram.enums,
        "types": pyrogram.types,
        "errors": pyrogram.errors,
        "utils": pyrogram.utils,
        "calls": pytgcalls,
        "config": config,
        "langs": langs,
        "ikb": pyrogram.helpers.ikb,
        "kb": pyrogram.helpers.kb,
        "shell": shell,
        "unpack": helpersdb.unpackInlineMessage,
        "inspect": inspect,
        "io": io,
        "re": re,
        "print": _print,
        "help": _help,
        "call_py": userbot.group_call,
        "c": userbot,
        "show_func": show_function,
        "list_func": list_functions,
        "show_imports": show_imports,
        "find_func": find_function_calls,
        "dump": dump,
        "resolve_attr": resolve_attr,
        "serialize": serialize,
    }
    message = next((obj for obj in gc.get_objects() if id(obj) == int(getids)), None)
    if message:
        eval_vars.update({"msg": message})
        eval_vars.update({"reply": message.reply_to_message})
        eval_vars.update({"chat": message.chat})
    before = datetime.now(UTC)
    prefix = ""
    result = None

    try:
        result = await aexec(code, eval_vars)
        out = out_buf.getvalue()

        if not out or result is not None:
            out = str(result) if result is not None else out

    except Exception as e:
        first_snip_idx = -1
        tb = traceback.extract_tb(e.__traceback__)
        for i, frame in enumerate(tb):
            if frame.filename == "<string>" or frame.filename.endswith("ast.py"):
                first_snip_idx = i
                break

        stripped_tb = tb[first_snip_idx:] if first_snip_idx >= 0 else tb
        formatted_tb = format_exception(e, tb=stripped_tb)
        prefix = "⚠️ Error while executing snippet\n\n"
        out = formatted_tb

    elapsed = fmtsec(before)

    if out.endswith("\n"):
        out = out[:-1]

    nav_buttons_data = [
        ("exec", f"execeval:{task_id}"),
        ("🗑 del", f"deleval:{task_id}"),
    ]

    user_markup = None

    check_vars = [
        result,
        eval_vars.get("btn"),
        eval_vars.get("reply_markup"),
        eval_vars.get("kb"),
        eval_vars.get("buttons"),
    ]

    for item in check_vars:
        if isinstance(item, (pyrogram.types.InlineKeyboardMarkup, list)) and item is not None:
            user_markup = item
            break

    final_buttons = None

    try:
        if user_markup:
            if isinstance(user_markup, pyrogram.types.InlineKeyboardMarkup):
                existing_rows = list(user_markup.inline_keyboard)
                nav_kb = pyrogram.helpers.ikb([nav_buttons_data])
                new_rows = existing_rows + list(nav_kb.inline_keyboard)
                final_buttons = pyrogram.types.InlineKeyboardMarkup(new_rows)

            elif isinstance(user_markup, list):
                new_list = list(user_markup)
                new_list.append(nav_buttons_data)
                final_buttons = pyrogram.helpers.ikb(new_list)
        else:
            final_buttons = pyrogram.helpers.ikb([nav_buttons_data])

    except Exception as e:
        print(f"Error Merging Buttons: {e}")
        final_buttons = pyrogram.helpers.ikb([nav_buttons_data])

    final_output = langs("eval_sukses").format(client.sukses, prefix, html.escape(code), html.escape(out), elapsed)

    if len(final_output) > 4096:
        with io.BytesIO(str.encode(out)) as out_file:
            out_file.name = "output.txt"
            sent_msg = await ctx.bot.send_document(
                chat_id=config.LOG_BACKUP,
                document=out_file,
            )
            doc_file_id = sent_msg.document.file_id
            await helpersdb.ctx.task_manager.create_task(
                helpersdb.auto_delete_message(ctx.bot, config.LOG_BACKUP, sent_msg.id, delay=5),
                name=f"deleted_{sent_msg.id}",
            )

        final_text = langs("eval_sukses").format(client.sukses, prefix, html.escape(code), f"{out[:120]}...", elapsed)

        media = pyrogram.types.InputMediaDocument(media=doc_file_id, caption=final_text)
        try:
            return await event.edit_message_media(media, reply_markup=final_buttons)
        except pyrogram.errors.MediaCaptionTooLong:
            final_text_cut = langs("eval_sukses").format(
                client.sukses, prefix, html.escape(code[:120]), f"{out[:120]}...", elapsed
            )
            media = pyrogram.types.InputMediaDocument(media=doc_file_id, caption=final_text_cut)
            return await event.edit_message_media(media, reply_markup=final_buttons)

    return await event.edit_message_caption(final_output, reply_markup=final_buttons)
