import asyncio
from datetime import datetime, timedelta
from io import BytesIO

from pyrogram.errors import (
    FloodPremiumWait,
    FloodWait,
    PeerIdInvalid,
    UsernameInvalid,
    UsernameNotOccupied,
)
from pyrogram.raw.functions.messages import DeleteHistory
from pyrogram.types import ChatPermissions

from src.config import DEFAULT_PREFIXES, DEVS, ctx, ubot_prefixes
from src.helpers import animate_proses


async def gban_cmd(client, message, langs):

    reply = message.reply_to_message
    proses = await animate_proses(message, client.proses, langs)
    try:
        target = reply.from_user.id if reply else message.text.split()[1]
    except (AttributeError, IndexError):
        return await proses.edit(langs("valid_user").format(client.gagal))
    prefix = ubot_prefixes.get(client.me.id, DEFAULT_PREFIXES)
    try:
        user = await client.get_users(target)
    except (PeerIdInvalid, KeyError, UsernameInvalid, UsernameNotOccupied):
        return await proses.edit(langs("need_meet").format(client.gagal))
    mention = user.mention
    user_id = user.id
    if user_id == client.me.id:
        return await proses.edit(langs("go_heal").format(client.gagal))
    if user_id in DEVS:
        try:
            await client.send_message(user_id, "<b>Gw mo gban lu dev!!</b>")
            return await proses.edit(langs("user_is_dev").format(client.gagal, user_id, mention))
        except Exception:
            pass
    db_gban = await ctx.db.get_list_from_var(client.me.id, "GBANNED")
    if user_id in db_gban:
        return await proses.edit(langs("already_gbanned").format(client.gagal, mention, message.command[0]))
    task_id = ctx.task_manager.start_task(client.me.id)
    await proses.edit(langs("running_tasks").format(client.proses, message.command[0], task_id, prefix[0]))
    done = 0
    fail = 0
    chats = await client.get_chat_id("global")
    try:
        for chat in chats:
            if not ctx.task_manager.is_active(task_id, client.me.id):
                break
            try:
                await client.ban_chat_member(chat, user_id)
                done += 1
                await asyncio.sleep(0.1)
            except (FloodWait, FloodPremiumWait) as e:
                await asyncio.sleep(int(e.value))
                await client.ban_chat_member(chat, user_id)
                done += 1
                await asyncio.sleep(0.1)
                continue
            except Exception:
                fail += 1
                continue
    finally:
        ctx.task_manager.end_task(task_id, client.me.id)

    await ctx.db.add_to_var(client.me.id, "GBANNED", user_id)
    await client.block_user(user_id)
    solve = await client.resolve_peer(user_id)
    await client.invoke(DeleteHistory(peer=(solve), max_id=0, revoke=True))
    result = langs("gbanned_result").format(
        client.warn,
        message.command[0].capitalize(),
        client.sukses,
        done,
        client.gagal,
        fail,
        client.klip,
        task_id,
        client.profil,
        mention,
    )
    return await proses.edit(result)


async def ungban_cmd(client, message, langs):

    reply = message.reply_to_message
    proses = await animate_proses(message, client.proses, langs)
    try:
        target = reply.from_user.id if reply else message.text.split()[1]
    except (AttributeError, IndexError):
        return await proses.edit(langs("valid_user").format(client.gagal))
    prefix = ubot_prefixes.get(client.me.id, DEFAULT_PREFIXES)
    try:
        user = await client.get_users(target)
    except (PeerIdInvalid, KeyError, UsernameInvalid, UsernameNotOccupied):
        return await proses.edit(langs("need_meet").format(client.gagal))
    mention = user.mention
    user_id = user.id
    db_gban = await ctx.db.get_list_from_var(client.me.id, "GBANNED")
    if user_id not in db_gban:
        return await proses.edit(langs("not_gbanned").format(client.gagal, mention))
    task_id = ctx.task_manager.start_task(client.me.id)
    await proses.edit(langs("running_tasks").format(client.proses, message.command[0], task_id, prefix[0]))
    done = 0
    fail = 0
    chats = await client.get_chat_id("global")
    try:
        for chat in chats:
            if not ctx.task_manager.is_active(task_id, client.me.id):
                break

            try:
                await client.unban_chat_member(chat, user_id)
                done += 1
                await asyncio.sleep(0.1)
            except (FloodWait, FloodPremiumWait) as e:
                await asyncio.sleep(int(e.value))
                await client.unban_chat_member(chat, user_id)
                done += 1
                await asyncio.sleep(0.1)
                continue
            except Exception:
                fail += 1
                continue
    finally:
        ctx.task_manager.end_task(task_id, client.me.id)

    await ctx.db.remove_from_var(client.me.id, "GBANNED", user_id)
    result = langs("gbanned_result").format(
        client.warn,
        message.command[0].capitalize(),
        client.sukses,
        done,
        client.gagal,
        fail,
        client.klip,
        task_id,
        client.profil,
        mention,
    )
    return await proses.edit(result)


async def gbanlist_cmd(client, message, langs):

    db_gban = await ctx.db.get_list_from_var(client.me.id, "GBANNED")
    proses = await animate_proses(message, client.proses, langs)
    if not db_gban:
        return await proses.edit(langs("gbanlist_empty").format(client.gagal, message.command[0]))
    teks = langs("gbanlist").format(client.sukses, message.command[0].capitalize())
    for num, user in enumerate(db_gban, 1):
        teks += f"{num}. {client.warn} <code>{user}</code>\n"
    if len(teks) > 4096:
        with BytesIO(str.encode(teks)) as f:
            f.name = "gbanlist.txt"
            try:
                await message.reply_document(document=f)
                return await proses.delete()
            except Exception as er:
                return await proses.edit(langs("error").format(client.gagal, str(er)))

    return await proses.edit(teks)


async def gmute_cmd(client, message, langs):

    reply = message.reply_to_message
    proses = await animate_proses(message, client.proses, langs)
    try:
        target = reply.from_user.id if reply else message.text.split()[1]
    except (AttributeError, IndexError):
        return await proses.edit(langs("valid_user").format(client.gagal))
    prefix = ubot_prefixes.get(client.me.id, DEFAULT_PREFIXES)

    try:
        user = await client.get_users(target)
    except (PeerIdInvalid, KeyError, UsernameInvalid, UsernameNotOccupied):
        return await proses.edit(langs("need_meet").format(client.gagal))

    mention = user.mention
    user_id = user.id
    if user_id == client.me.id:
        return await proses.edit(langs("go_heal").format(client.gagal))
    if user_id in DEVS:
        try:
            await client.send_message(user_id, "<b>gw mo gmute lu dev!!</b>")
            return await proses.edit(langs("user_is_dev").format(client.gagal, user_id, mention))
        except Exception:
            pass
    db_gmute = await ctx.db.get_list_from_var(client.me.id, "GMUTE")
    if user_id in db_gmute:
        return await proses.edit(langs("already_gbanned").format(client.gagal, mention, message.command[0]))
    task_id = ctx.task_manager.start_task(client.me.id)
    await proses.edit(langs("running_tasks").format(client.proses, message.command[0], task_id, prefix[0]))
    done = 0
    fail = 0
    chats = await client.get_chat_id("group")
    try:
        for chat in chats:
            if not ctx.task_manager.is_active(task_id, client.me.id):
                break
            try:
                await client.restrict_chat_member(chat, user_id, ChatPermissions())
                done += 1
                await asyncio.sleep(0.1)
            except (FloodWait, FloodPremiumWait) as e:
                await asyncio.sleep(int(e.value))
                await client.restrict_chat_member(chat, user_id, ChatPermissions())
                done += 1
                await asyncio.sleep(0.1)
                continue
            except Exception:
                fail += 1
                continue
    finally:
        ctx.task_manager.end_task(task_id, client.me.id)

    await ctx.db.add_to_var(client.me.id, "GMUTE", user_id)
    result = langs("gbanned_result").format(
        client.warn,
        message.command[0].capitalize(),
        client.sukses,
        done,
        client.gagal,
        fail,
        client.klip,
        task_id,
        client.profil,
        mention,
    )
    return await proses.edit(result)


async def ungmute_cmd(client, message, langs):

    reply = message.reply_to_message
    proses = await animate_proses(message, client.proses, langs)
    try:
        target = reply.from_user.id if reply else message.text.split()[1]
    except (AttributeError, IndexError):
        return await proses.edit(langs("valid_user").format(client.gagal))
    prefix = ubot_prefixes.get(client.me.id, DEFAULT_PREFIXES)
    try:
        user = await client.get_users(target)
    except (PeerIdInvalid, KeyError, UsernameInvalid, UsernameNotOccupied):
        return await proses.edit(langs("need_meet").format(client.gagal))
    mention = user.mention
    user_id = user.id
    db_gmute = await ctx.db.get_list_from_var(client.me.id, "GMUTE")
    if user_id not in db_gmute:
        return await proses.edit(langs("already_gbanned").format(client.gagal, mention, message.command[0]))
    task_id = ctx.task_manager.start_task(client.me.id)
    await proses.edit(langs("running_tasks").format(client.proses, message.command[0], task_id, prefix[0]))
    done = 0
    fail = 0
    chats = await client.get_chat_id("group")
    try:
        for chat in chats:
            if not ctx.task_manager.is_active(task_id, client.me.id):
                break

            try:
                await client.unban_member(chat, user_id, ChatPermissions())
                done += 1
                await asyncio.sleep(0.1)
            except (FloodWait, FloodPremiumWait) as e:
                await asyncio.sleep(int(e.value))
                await client.unban_member(chat, user_id, ChatPermissions())
                done += 1
                await asyncio.sleep(0.1)
                continue
            except Exception:
                fail += 1
                continue
    finally:
        ctx.task_manager.end_task(task_id, client.me.id)

    await ctx.db.remove_from_var(client.me.id, "GMUTE", user_id)
    result = langs("gbanned_result").format(
        client.warn,
        message.command[0].capitalize(),
        client.sukses,
        done,
        client.gagal,
        fail,
        client.klip,
        task_id,
        client.profil,
        mention,
    )
    return await proses.edit(result)


async def gmutelist_cmd(client, message, langs):

    db_gban = await ctx.db.get_list_from_var(client.me.id, "GMUTE")
    proses = await animate_proses(message, client.proses, langs)
    if not db_gban:
        return await proses.edit(langs("gbanlist_empty").format(client.gagal, message.command[0]))
    teks = langs("gbanlist").format(client.sukses, message.command[0].capitalize())
    for num, user in enumerate(db_gban, 1):
        teks += f"{num}. {client.warn} <code>{user}</code>\n"
    if len(teks) > 4096:
        with BytesIO(str.encode(teks)) as f:
            f.name = "gmutelist.txt"
            try:
                await message.reply_document(document=f)
                return await proses.delete()
            except Exception as er:
                return await proses.edit(langs("error").format(client.gagal, str(er)))
    return await proses.edit(teks)


async def kickall_cmd(client, message, langs):

    reply = message.reply_to_message
    proses = await animate_proses(message, client.proses, langs)
    try:
        target = reply.from_user.id if reply else message.text.split()[1]
    except (AttributeError, IndexError):
        return await proses.edit(langs("valid_user").format(client.gagal))
    prefix = ubot_prefixes.get(client.me.id, DEFAULT_PREFIXES)
    try:
        user = await client.get_users(target)
    except (PeerIdInvalid, KeyError, UsernameInvalid, UsernameNotOccupied):
        return await proses.edit(langs("need_meet").format(client.gagal))
    mention = user.mention
    user_id = user.id

    if user_id == client.me.id:
        return await proses.edit(langs("go_heal").format(client.gagal))
    if user_id in DEVS:
        try:
            await client.send_message(user_id, "<b>Gw mo kickall lu dev!!</b>")
            return await proses.edit(langs("user_is_dev").format(client.gagal, user_id, mention))
        except Exception:
            pass
    task_id = ctx.task_manager.start_task(client.me.id)
    await proses.edit(langs("running_tasks").format(client.proses, message.command[0], task_id, prefix[0]))
    done = 0
    fail = 0
    chats = await client.get_chat_id("global")
    try:
        for chat in chats:
            if not ctx.task_manager.is_active(task_id, client.me.id):
                break
            try:
                await client.ban_chat_member(chat, user_id, until_date=datetime.now() + timedelta(minutes=2))
                done += 1
                await asyncio.sleep(0.5)
            except Exception:
                fail += 1
            except (FloodWait, FloodPremiumWait) as e:
                await asyncio.sleep(int(e.value))
                await client.ban_chat_member(chat, user_id, until_date=datetime.now() + timedelta(minutes=2))
                done += 1
                await asyncio.sleep(0.5)
    finally:
        ctx.task_manager.end_task(task_id, client.me.id)

    result = langs("gbanned_result").format(
        client.warn,
        message.command[0].capitalize(),
        client.sukses,
        done,
        client.gagal,
        fail,
        client.klip,
        task_id,
        client.profil,
        mention,
    )
    return await proses.edit(result)
