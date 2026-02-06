from pyrogram.errors import PeerIdInvalid, UsernameInvalid, UsernameNotOccupied

from src.config import ctx
from src.helpers import animate_proses


async def addsudo_cmd(client, message, langs):

    pros = await animate_proses(message, client.proses, langs)
    reply = message.reply_to_message
    try:
        target = reply.from_user.id if reply else message.text.split()[1]
    except (AttributeError, IndexError):
        return await pros.edit(
            langs("valid_user").format(client.gagal),
        )
    try:
        user = await client.get_users(target)
    except (PeerIdInvalid, KeyError, UsernameInvalid, UsernameNotOccupied, IndexError):
        return await pros.edit(langs("need_meet").format(client.gagal))

    sudo_users = await ctx.db.get_list_from_var(client.me.id, "SUDOERS")

    if user.id in sudo_users:
        return await pros.edit(
            langs("user_already_sudo").format(client.gagal, user.first_name, user.last_name or "", user.id)
        )

    try:
        await ctx.db.add_to_var(client.me.id, "SUDOERS", user.id)
        return await pros.edit(
            langs("user_addto_sudo").format(client.sukses, user.first_name, user.last_name or "", user.id)
        )
    except Exception as error:
        return await pros.edit(langs("error").format(client.gagal, str(error)))


async def delsudo_cmd(client, message, langs):

    pros = await animate_proses(message, client.proses, langs)
    sudo_users = await ctx.db.get_list_from_var(client.me.id, "SUDOERS")

    if len(message.command) > 1 and message.command[1] == "all":
        for user in sudo_users:
            await ctx.db.remove_from_var(client.me.id, "SUDOERS", user)
        return await pros.edit(langs("user_deleted_allsudo").format(client.sukses))
    reply = message.reply_to_message
    try:
        target = reply.from_user.id if reply else message.text.split()[1]
    except (AttributeError, IndexError):
        return await pros.edit(
            langs("valid_user").format(client.gagal),
        )
    try:
        user = await client.get_users(target)
    except (PeerIdInvalid, KeyError, UsernameInvalid, UsernameNotOccupied, IndexError):
        return await pros.edit(langs("need_meet").format(client.gagal))
    if user.id not in sudo_users:
        return await pros.edit(langs("user_notin_sudo").format(client.gagal, user.mention))

    try:
        await ctx.db.remove_from_var(client.me.id, "SUDOERS", user.id)
        return await pros.edit(langs("user_delete_sudo").format(client.sukses, user.mention))
    except Exception as error:
        return await pros.edit(langs("error").format(client.gagal, str(error)))


async def sudolist_cmd(client, message, langs):

    pros = await animate_proses(message, client.proses, langs)

    sudo_users = await ctx.db.get_list_from_var(client.me.id, "SUDOERS")

    if not sudo_users:
        return await pros.edit(langs("sudolist_empty").format(client.gagal))

    sudo_list = []
    teks = langs("user_sudolist")

    for index, user_id in enumerate(sudo_users, 1):
        try:
            user = await client.get_users(int(user_id))
            user_name = f"{user.first_name} {user.last_name or ''}".strip()

            prefix = "╰➤" if index == len(sudo_users) else "➜"
            sudo_list.append(f"{prefix} [{user_name}](tg://user?id={user_id}) | <code>{user_id}</code>")
        except PeerIdInvalid:
            await ctx.db.remove_from_var(client.me.id, "SUDOERS", user_id)
        except Exception as e:
            return await pros.edit(langs("error").format(client.gagal, str(e)))

    if not sudo_list:
        return await pros.edit(langs("user_sudolist_deleted").format(client.gagal))
    response = teks + "\n".join(sudo_list)
    return await pros.edit(response)
