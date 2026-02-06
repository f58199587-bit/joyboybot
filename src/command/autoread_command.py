from src.config import ctx
from src.helpers import animate_proses


async def autoread_cmd(client, message, langs):
    proses = await animate_proses(message, client.proses, langs)
    if len(message.command) < 2:
        await proses.edit(langs("valid_command").format(client.gagal))
        return

    query, value = client.extract_type_and_text(message)
    query_lower = query.lower()

    read_configs = {
        "group": "READ_GC",
        "private": "READ_US",
        "bot": "READ_BOT",
        "channel": "READ_CH",
        "tag": "READ_MENTION",
        "all": "READ_ALL",
    }

    if query_lower == "time":
        if value.isnumeric():
            lmt = int(value)
            await ctx.db.set_var(client.me.id, "TIME_READ", lmt)
            await proses.edit(langs("autoread_time_set").format(client.sukses, lmt))
        else:
            await proses.edit(langs("give_seconds").format(client.gagal))
        return

    elif query_lower in read_configs:
        key = read_configs[query_lower]
        if value.lower() == "on":
            await ctx.db.set_var(client.me.id, key, True)
            await proses.edit(langs("autoread_turned").format(client.sukses, query, "on"))
        elif value.lower() == "off":
            await ctx.db.remove_var(client.me.id, key)
            await proses.edit(langs("autoread_turned").format(client.sukses, query, "off"))
        else:
            await proses.edit(langs("on_off").format(client.gagal))
        return

    elif query_lower == "status":
        time_read = await ctx.db.get_var(client.me.id, "TIME_READ") or 3600

        status_items = [
            ("Group", "READ_GC", client.profil),
            ("Private", "READ_US", client.msg),
            ("Bot", "READ_BOT", client.robot),
            ("Channel", "READ_CH", client.klip),
            ("Mention", "READ_MENTION", client.owner),
            ("All", "READ_ALL", client.speed),
        ]

        status_lines = [langs("autoread_time").format(client.sukses, time_read)]
        for name, key, icon in status_items:
            status = (
                langs("active").format(client.sukses)
                if await ctx.db.get_var(client.me.id, key)
                else langs("deactive").format(client.gagal)
            )
            status_lines.append(f"{icon}**{name}:** {status}")

        status_text = langs("autoread_status").format(client.proses) + "\n".join(status_lines)
        return await proses.edit(status_text)

    else:
        return await proses.edit(langs("valid_command").format(client.gagal))
