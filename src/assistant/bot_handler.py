from datetime import datetime

from src.command import (
    add_prem_user,
    add_seller,
    addexpired_user,
    backup,
    button_bot,
    cb_gitpull2,
    cb_shell,
    cek_expired,
    cmd_eval,
    copymsg_bot,
    get_prem_user,
    get_seles_user,
    getid_bot,
    incoming_message,
    lapor_bug,
    make_pack,
    make_stickers,
    mass_report,
    outgoing_reply,
    remove_stickers,
    request_bot,
    restart_userbot,
    restore,
    send_broadcast,
    send_ubot_1,
    send_ubot_2,
    set_plan,
    setads_bot,
    setimg_start,
    settings_language,
    sewa_expired,
    start_home,
    un_prem_user,
    un_seller,
    unexpired,
)
from src.config import LOG_BACKUP
from src.helpers import mycmd
from src.logs import logger


async def notify_log(client, message):
    if message.command[0] in ["id", "kontol"]:
        return
    try:
        date_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        user_id = message.from_user.id if message.from_user else "Unknown"
        chat_id = message.chat.id if message.chat else "Unknown"
        chat_username = f"@{message.chat.username}" if message.chat.username else "Private Group"
        command = message.text
        error_message = (
            f"<b>Date:</b> {date_time}\n"
            f"<b>Chat ID:</b> {chat_id}\n"
            f"<b>Chat Username:</b> {chat_username}\n"
            f"<b>User ID:</b> {user_id}\n"
            f"<b>Command/Text:</b>\n<pre language='python'><code>{command}</code></pre>\n\n"
        )
        await client.send_message(LOG_BACKUP, error_message)
    except Exception:
        return


@mycmd(
    [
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
    ],
    scope="bot",
    private=True,
)
async def _(client, message, langs):
    await notify_log(client, message)
    try:
        command = message.command
        logger.info(f"Bot command:{command}")
        if command[0] == "setimg":
            return await setimg_start(client, message, langs)
        elif command[0] == "start":
            return await start_home(client, message, langs)
        elif command[0] == "restart":
            return await restart_userbot(client, message, langs)
        elif command[0] == "button":
            return await button_bot(client, message, langs)
        elif command[0] == "id":
            return await getid_bot(client, message, langs)
        elif command[0] == "request":
            return await request_bot(client, message, langs)
        elif command[0] == "bug":
            return await lapor_bug(client, message, langs)
        elif command[0] == "setads":
            return await setads_bot(client, message, langs)
        elif command[0] == "getubot":
            return await send_ubot_1(client, message, langs)
        elif command[0] == "cekubot":
            return await send_ubot_2(client, message, langs)
        elif command[0] == "restore":
            return await restore(client, message, langs)
        elif command[0] == "backup":
            return await backup(client, message, langs)
        elif command[0] in ["sh", "shell"]:
            return await cb_shell(client, message, langs)
        elif command[0] in ["e", "eval"]:
            return await cmd_eval(client, message, langs)
        elif command[0] in ["reboot", "update", "reload"]:
            return await cb_gitpull2(client, message, langs)
        elif command[0] == "kontol":
            return await copymsg_bot(client, message, langs)
        elif command[0] == "kang":
            return await make_stickers(client, message, langs)
        elif command[0] == "unkang":
            return await remove_stickers(client, message, langs)

        elif command[0] in ["lite", "basic", "pro", "addprem"]:
            return await add_prem_user(client, message, langs)
        elif command[0] == "unprem":
            return await un_prem_user(client, message, langs)
        elif command[0] == "listseller":
            return await get_seles_user(client, message, langs)
        elif command[0] == "addexpired":
            return await addexpired_user(client, message, langs)
        elif command[0] == "cek":
            return await cek_expired(client, message, langs)
        elif command[0] == "unexpired":
            return await unexpired(client, message, langs)
        elif command[0] == "unseller":
            return await un_seller(client, message, langs)
        elif command[0] == "addseller":
            return await add_seller(client, message, langs)
        elif command[0] == "listprem":
            return await get_prem_user(client, message, langs)
        elif command[0] == "broadcast":
            return await send_broadcast(client, message, langs)
        elif command[0] == "report":
            return await mass_report(client, message, langs)
        elif command[0] == "setplan":
            return await set_plan(client, message, langs)
        elif command[0] == "addpack":
            return await make_pack(client, message, langs)
        elif command[0] == "sewa":
            return await sewa_expired(client, message, langs)
        elif command[0] == "langs":
            return await settings_language(client, message, langs)
    except Exception:
        raise


@mycmd._costum_cmd("OUTGOING", scope="bot")
async def _(client, message, langs):
    return await outgoing_reply(client, message, langs)


@mycmd._costum_cmd("INCOMING", scope="bot")
async def _(client, message, langs):
    return await incoming_message(client, message, langs)
