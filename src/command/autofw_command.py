from datetime import datetime

from src.config import AUTOFW_STATUS, ctx
from src.helpers import AutoForwardHandler, Tools, animate_proses


async def autofw_cmd(client, message, langs):

    auto_forward_handler = AutoForwardHandler()
    msg = await animate_proses(message, client.proses, langs)
    type, value = client.extract_type_and_text(message)
    status_autofw = await ctx.db.get_var(client.me.id, "AUTOFW_GCAST_TEXT")
    if type == "on":
        if not status_autofw:
            return await msg.edit(langs("autofw_need_link").format(client.gagal, message.text.split()[0]))
        await ctx.db.set_var(client.me.id, "AUTOFW", True)
        if client.me.id not in AUTOFW_STATUS:
            AUTOFW_STATUS.append(client.me.id)
            await ctx.task_manager.create_task(auto_forward_handler.send_forward(client), name=f"autofw_{client.me.id}")
            return await msg.edit(langs("autofw_turned").format(client.sukses, type))
    elif type == "off":
        try:
            AUTOFW_STATUS.remove(client.me.id)
        except Exception:
            pass
        await ctx.db.remove_var(client.me.id, "AUTOFW")
        return await msg.edit(langs("autofw_turned").format(client.gagal, type))
    elif type == "add":
        try:
            target, messageids = Tools.get_link(value)
        except TypeError:
            return await msg.edit(
                langs("autofw_need_link").format(client.gagal, message.text.split()[0]),
                disable_web_page_preview=True,
            )
        args = await client.get_messages(target, messageids)
        if args is None:
            return await msg.edit(
                langs("autofw_need_link").format(client.gagal, message.text.split()[0]),
                disable_web_page_preview=True,
            )
        await ctx.db.set_var(client.me.id, "AUTOFW_GCAST_TEXT", value)
        return await msg.edit(
            langs("autofw_saved").format(client.sukses),
            disable_web_page_preview=True,
        )
    elif type == "delay":
        await ctx.db.set_var(client.me.id, "DELAY_AUTOFW", value)
        return await msg.edit(langs("autofw_delay").format(client.sukses, value))
    elif type == "del":
        try:
            await ctx.db.remove_var(client.me.id, "AUTOFW_GCAST_TEXT")
            return await msg.edit(langs("autofw_deleted").format(client.sukses))
        except Exception as error:
            return await msg.edit(langs("error").format(client.gagal, str(error)))

    elif type == "get":
        if not status_autofw:
            return await msg.edit(langs("autofw_empty").format(client.gagal))
        return await msg.edit(
            langs("autofw_found").format(client.sukses, status_autofw),
            disable_web_page_preview=True,
        )

    elif type == "status":
        status = await ctx.db.get_var(client.me.id, "AUTOFW")
        delay = await ctx.db.get_var(client.me.id, "DELAY_AUTOFW") or 300
        msgs = await ctx.db.get_var(client.me.id, "AUTOFW_GCAST_TEXT")
        rounds = await ctx.db.get_var(client.me.id, "ROUNDSFW") or 0
        last_broadcast = await ctx.db.get_var(client.me.id, "LAST_TIME_FW") or 0
        status_text = langs("active").format(client.sukses) if status else langs("deactive").format(client.gagal)
        last_broadcast_time = (
            f"<code>{datetime.utcfromtimestamp(last_broadcast).strftime('%Y-%m-%d %H:%M:%S')} UTC</code>"
            if last_broadcast
            else langs("autobc_not_running")
        )
        total_groups = await ctx.db.get_var(client.me.id, "SUCCESFW_GROUP") or 0
        return await msg.edit(
            langs("autofw_status").format(status_text, total_groups, delay, msgs, rounds, last_broadcast_time),
            disable_web_page_preview=True,
        )
    else:
        return await msg.edit(langs("valid_command").format(client.gagal))
