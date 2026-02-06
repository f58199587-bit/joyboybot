import asyncio
import os
import random
import traceback
from datetime import datetime
from io import BytesIO
from time import time

from pyrogram import enums, raw
from pyrogram.enums import ChatMemberStatus, ChatType
from pyrogram.errors import (
    ChannelPrivate,
    FloodPremiumWait,
    FloodWait,
    PeerIdInvalid,
    UsernameOccupied,
    UserNotParticipant,
)
from pyrogram.raw import functions

from src.config import DEFAULT_PREFIXES, HELPABLE, ctx, ubot_prefixes
from src.helpers import (
    Tools,
    animate_proses,
    get_time,
    start_time,
)
from src.logs import logger

RANDOM_EMOJIS = [
    "😀",
    "😂",
    "😍",
    "😎",
    "😢",
    "😡",
    "👍",
    "👎",
    "🙏",
    "👏",
    "❤️",
    "🗿",
    "😭",
    "🔥",
]


async def set_pong_message(user_id, new_message):
    await ctx.db.set_var(user_id, "text_ping", new_message)
    return


async def set_utime_message(user_id, new_message):
    await ctx.db.set_var(user_id, "text_uptime", new_message)
    return


async def set_owner_message(user_id, new_message):
    await ctx.db.set_var(user_id, "text_owner", new_message)
    return


async def set_ubot_message(user_id, new_message):
    await ctx.db.set_var(user_id, "text_ubot", new_message)
    return


async def set_gcast_message(user_id, new_message):
    await ctx.db.set_var(user_id, "text_gcast", new_message)
    return


async def set_sukses_message(user_id, new_message):
    await ctx.db.set_var(user_id, "text_sukses", new_message)
    return


async def set_help_message(user_id, new_message):
    await ctx.db.set_var(user_id, "text_help", new_message)
    return


costumtext_query = {
    "ping": set_pong_message,
    "uptime": set_utime_message,
    "owner": set_owner_message,
    "ubot": set_ubot_message,
    "proses": set_gcast_message,
    "sukses": set_sukses_message,
    "help": set_help_message,
}


async def blocked_cmd(client, message, langs):
    proses = await animate_proses(message, client.proses, langs)

    users = await client.invoke(raw.functions.contacts.GetBlocked(offset=0, limit=2000))

    blocked_users = []
    for blocked_item in users.blocked:
        peer = blocked_item.peer_id
        if isinstance(peer, raw.types.PeerUser):
            blocked_users.append(peer.user_id)

    if message.command[0] == "blocked":
        return await proses.edit(langs("blocked_users").format(client.sukses, len(blocked_users)))

    elif message.command[0] == "unblockall":
        sukses = 0
        for user_id in blocked_users:
            try:
                await client.unblock_user(user_id)
                sukses += 1
            except Exception:
                continue

        return await proses.edit(langs("unblock_all").format(client.sukses, sukses, len(blocked_users)))


async def settext_cmd(client, message, langs):

    pong_, uptime_, owner_, ubot_, proses_, sukses_ = await client.get_costum_text()
    pros = await animate_proses(message, client.proses, langs)

    args = message.text.split(maxsplit=2)
    variable = args[1]
    new_message = client.new_arg(message)
    if variable in costumtext_query:
        await costumtext_query[variable](client.me.id, new_message)
        return await pros.edit(langs("set_text").format(client.sukses, variable))
    return await pros.edit(langs("give_prompt").format(client.gagal))


async def mping_cmd(client, message, langs):
    pong_, uptime_, owner_, ubot_, proses_, sukses_ = await client.get_costum_text()
    proses = await message.edit_or_reply(langs("proses_msg").format(client.proses))
    start = datetime.now()
    await client.invoke(raw.functions.Ping(ping_id=0))
    end = datetime.now()
    upnya = await get_time((time() - start_time))
    duration = round((end - start).microseconds / 100000, 2)
    plan_mode = await ctx.db.get_var(client.me.id, "plan")
    if plan_mode in ["is_pro", "basic"]:
        _ping = (
            f"<b>{client.ping}{pong_}:</b> {duration} ms\n"
            f"<b>{client.uptime}{uptime_}:</b> {upnya}\n"
            f"<b>{client.owner}{owner_}</b>"
        )
    else:
        _ping = f"<b>{client.ping}{pong_}:</b> {duration} ms\n"
    return await proses.edit(_ping)


async def add_absen(user_id, text):
    auto_text = await ctx.db.get_var(user_id, "TEXT_ABSEN") or []
    auto_text.append(text)
    await ctx.db.set_var(user_id, "TEXT_ABSEN", auto_text)


async def absen_cmd(client, message, langs):
    txt = await ctx.db.get_var(client.me.id, "TEXT_ABSEN")
    if len(message.command) == 1:
        if not txt:
            return
        try:
            psn = random.choice(txt)
            return await message.edit_or_reply(psn)
        except Exception:
            pass
    else:
        command, variable = message.command[:2]
        if variable.lower() == "text":
            for user_id in ctx.session.get_list():
                value = " ".join(message.command[2:])
                await add_absen(user_id, value)

        else:
            return


async def setprefix_cmd(client, message, langs):

    pong_, uptime_, owner_, ubot_, proses_, sukses_ = await client.get_costum_text()
    pros = await animate_proses(message, client.proses, langs)
    if len(message.command) < 2:
        message.text.split()[0]
        return await pros.edit(langs("usage_setprefix").format(client.gagal, message.text.split()[0]))
    ub_prefix = []
    for prefix in message.command[1:]:
        if prefix.lower() == "none":
            ub_prefix.append("")
        else:
            ub_prefix.append(prefix)
    try:
        ubot_prefixes[client.me.id] = ub_prefix
        await ctx.db.set_pref(client.me.id, ub_prefix)
        parsed_prefix = " ".join(f"<code>{prefix}</code>" for prefix in ub_prefix if prefix) or "none"
        return await pros.edit(langs("prefix_setto").format(client.sukses, parsed_prefix))
    except Exception as error:
        return await pros.edit(langs("error").format(client.gagal, str(error)))


async def setonline_cmd(client, message, langs):
    rep = message.reply_to_message
    if len(message.command) == 1 and not rep:
        return await message.edit_or_reply(langs("usage_setonline").format(client.gagal, message.text.split()[0]))
    pros = await animate_proses(message, client.proses, langs)
    handle = message.text.split(None, 1)[1]
    value = False if handle.lower() == "off" else True
    try:
        await client.invoke(functions.account.UpdateStatus(offline=value))
        return await pros.edit(langs("online_setto").format(client.sukses, handle))
    except Exception as e:
        return await pros.edit(langs("error").format(client.gagal, str(e)))


async def unblock_cmd(client, message, langs):

    user_id = await client.extract_user(message)
    if not user_id:
        return await message.edit_or_reply(langs("valid_user").format(client.gagal))
    pros = await animate_proses(message, client.proses, langs)
    try:
        user = await client.get_users(user_id)
    except PeerIdInvalid:
        return await pros.edit(langs("need_meet").format(client.gagal))
    except Exception:
        return await pros.edit(langs("error").format(client.gagal))
    if user.id == client.me.id:
        return await pros.delete()
    await client.unblock_user(user.id)
    return await pros.edit(langs("blocked_user").format(client.sukses, message.command[0], user.mention))


async def block_cmd(client, message, langs):

    user_id = await client.extract_user(message)
    if not user_id:
        return await message.edit_or_reply(langs("valid_user").format(client.gagal))
    pros = await animate_proses(message, client.proses, langs)
    try:
        user = await client.get_users(user_id)
    except PeerIdInvalid:
        return await pros.edit(langs("need_meet").format(client.gagal))
    except Exception as e:
        return await pros.edit(langs("error").format(client.gagal, str(e)))
    if user.id == client.me.id:
        return await pros.delete()
    await client.block_user(user_id)
    return await pros.edit(langs("blocked_user").format(client.sukses, message.command[0], user.mention))


async def setname_cmd(client, message, langs):

    pros = await animate_proses(message, client.proses, langs)
    rep = message.reply_to_message
    if len(message.command) == 1 and not rep:
        return await pros.edit(langs("setname_valid").format(client.gagal))
    elif len(message.command) > 1:
        nama = message.text.split(None, 2)
        name = nama[1]
        namee = nama[2] if len(nama) > 2 else ""

        try:
            await client.update_profile(first_name=name)
            await client.update_profile(last_name=namee)
            return await pros.edit(langs("setname_setto").format(client.sukses, name, namee))
        except Exception as e:
            return await pros.edit(langs("error").format(client.gagal, str(e)))


async def setuname_cmd(client, message, langs):

    rep = message.reply_to_message
    if len(message.command) == 1 and not rep:
        return await message.edit_or_reply(langs("setusername_valid").format(client.gagal))
    pros = await animate_proses(message, client.proses, langs)
    if rep:
        uname = rep.text or rep.caption
    elif len(message.command) > 1:
        nama = message.text.split(None, 1)
        uname = nama[1]
    else:
        return await pros.edit(langs("setusername_valid").format(client.gagal))

    try:
        await client.set_username(username=uname)
        return await pros.edit(langs("setusername_setto").format(client.sukses, uname))
    except (FloodWait, FloodPremiumWait) as e:
        wait = int(e.value)
        await asyncio.sleep(wait)
        await client.set_username(username=uname)
        return await pros.edit(langs("setusername_setto").format(client.sukses, uname))
    except UsernameOccupied:
        return await pros.edit(langs("setusername_taken").format(client.gagal, uname))
    except Exception:
        return await pros.edit(langs("error").format(client.gagal))


async def remuname_cmd(client, message, langs):

    pros = await animate_proses(message, client.proses, langs)

    try:
        await client.set_username(username="")
        return await pros.edit(langs("setuserame_none").format(client.sukses))
    except Exception as e:
        return await pros.edit(langs("error").format(client.gagal, str(e)))


async def setbio_cmd(client, message, langs):

    pros = await animate_proses(message, client.proses, langs)
    rep = message.reply_to_message
    if len(message.command) == 1 and not rep:
        return await pros.edit(langs("setbio_valid").format(client.gagal))
    if rep:
        bio = rep.text or rep.caption
    elif len(message.command) > 1:
        bio = message.text.split(None, 1)[1]
    try:
        await client.update_profile(bio=bio)
        return await pros.edit(langs("setbio_setto").format(client.sukses, bio))
    except Exception as e:
        return await pros.edit(langs("error").format(client.gagal, str(e)))


async def adminlist_cmd(client, message, langs):

    pros = await animate_proses(message, client.proses, langs)
    a_chats = []
    me = await client.get_me()
    async for dialog in client.get_dialogs():
        try:
            tipe = dialog.chat.type
            if tipe in (enums.ChatType.SUPERGROUP, enums.ChatType.GROUP):
                try:
                    gua = await dialog.chat.get_member(int(me.id))
                    if gua.status in (
                        enums.ChatMemberStatus.OWNER,
                        enums.ChatMemberStatus.ADMINISTRATOR,
                    ):
                        a_chats.append(dialog.chat)
                except Exception:
                    continue
        except Exception:
            continue

    if len(a_chats) == 0:
        return await pros.edit(langs("adminslist_empty").format(client.gagal))
    text = langs("adminslist")
    for count, chat in enumerate(a_chats, 1):
        try:
            title = chat.title
        except Exception:
            title = langs("private_group")
        if count == len(a_chats):
            text += f"<b>╰➤ {title}</b>\n"
        else:
            text += f"<b>➜ {title}</b>\n"

    if len(text) > 4096:
        with BytesIO(str.encode(text)) as out_file:
            out_file.name = "adminlist.txt"
            await message.reply_document(
                document=out_file,
            )
            os.remove(out_file)
            return await pros.delete()
    return await pros.edit(text)


async def setpp_cmd(client, message, langs):

    replied = message.reply_to_message
    pros = await animate_proses(message, client.proses, langs)

    if not replied or not replied.media:
        return await pros.edit(langs("reply_media").format(client.gagal))

    if replied.photo or (replied.document and "image" in replied.document.mime_type):
        prop = await client.download_media(replied, in_memory=True)
        output = BytesIO(prop.getvalue())
        output.name = "pp.jpg"

        try:
            await client.set_profile_photo(photo=output)
            return await pros.edit(langs("profile_updated").format(client.sukses))
        except Exception as e:
            return await pros.edit(langs("error").format(client.gagal, str(e)))

    elif replied.video or (replied.document and "video" in replied.document.mime_type):
        mime = replied.video.mime_type if replied.video else replied.document.mime_type
        if "mp4" not in mime:
            return await pros.edit(langs("unsupported_type").format(client.gagal))

        prop = await client.download_media(replied, in_memory=True)
        output = BytesIO(prop.getvalue())
        output.name = "pp.mp4"

        try:
            await client.set_profile_photo(video=output)
            return await pros.edit(langs("profile_updated").format(client.sukses))
        except Exception as e:
            return await pros.edit(langs("error").format(client.gagal, str(e)))

    else:
        return await pros.edit(langs("reply_media").format(client.gagal))


async def mestats_cmd(client, message, langs):

    pros = await animate_proses(message, client.proses, langs)
    start = datetime.now()
    pc = 0
    groups = 0
    super_groups = 0
    channels = 0
    bots = 0
    adminchats = 0
    banned = 0
    here = set()
    gue = await client.get_me()

    try:
        async for dialog in client.get_dialogs():
            try:
                if dialog.chat.type == ChatType.PRIVATE:
                    pc += 1
                elif dialog.chat.type == ChatType.BOT:
                    bots += 1
                elif dialog.chat.type == ChatType.GROUP:
                    groups += 1
                    ucel = await dialog.chat.get_member(int(gue.id))
                    if ucel.status in (
                        ChatMemberStatus.OWNER,
                        ChatMemberStatus.ADMINISTRATOR,
                    ):
                        adminchats += 1
                elif dialog.chat.type == ChatType.SUPERGROUP:
                    super_groups += 1
                    user_s = await dialog.chat.get_member(int(gue.id))
                    if user_s.status in (
                        ChatMemberStatus.OWNER,
                        ChatMemberStatus.ADMINISTRATOR,
                    ):
                        adminchats += 1
                elif dialog.chat.type == ChatType.CHANNEL:
                    channels += 1
            except ChannelPrivate:
                banned += 1
                here.add(dialog.chat.id)
                continue
            except UserNotParticipant:
                await client.leave_chat(dialog.chat.id)
                continue
    except ChannelPrivate:
        banned += 1
        here.add(dialog.chat.id)

    end = datetime.now()
    waktu = (end - start).seconds

    if not here:
        here = 0
    result = langs("mestats").format(
        client.sukses, waktu, pc, groups, super_groups, channels, adminchats, bots, banned, here
    )
    return await pros.edit(result)


async def react_cmd(client, message, langs):

    proses = await animate_proses(message, client.proses, langs)
    sukses = 0
    failed = 0

    if len(message.command) not in [2, 3]:
        return await proses.edit(langs("react_valid").format(client.gagal, message.text.split()[0]))

    task_id = ctx.task_manager.start_task(client.me.id)
    try:
        if len(message.command) == 3:
            chat_id = message.text.split()[1]
            emoji = message.text.split()[2]
        else:
            chat_id = message.chat.id
            emoji = message.text.split()[1]

        if emoji.lower() == "random":
            emoji = random.choice(RANDOM_EMOJIS)

        prefix = ubot_prefixes.get(client.me.id, DEFAULT_PREFIXES)

        await proses.edit(langs("running_tasks").format(client.proses, message.command[0], prefix[0], task_id))
        for user_id in ctx.session.get_list():
            c = ctx.session.get_session(user_id)
            if c:
                async for m in c.get_chat_history(chat_id):
                    if not ctx.task_manager.is_active(task_id, client.me.id):
                        break
                    await asyncio.sleep(0.5)
                    message_id = m.id
                    await asyncio.sleep(0.5)
                    try:
                        await c.send_reaction(chat_id=chat_id, message_id=message_id, emoji=emoji)
                        sukses += 1
                    except Exception:
                        failed += 1
    except Exception as er:
        return await proses.edit(langs("error").format(client.gagal, str(er)))
    finally:
        ctx.task_manager.end_task(task_id, client.me.id)
    return await proses.edit(langs("react_result").format(client.sukses, chat_id, emoji, sukses, failed))


async def react2_cmd(client, message, langs):

    reply = message.reply_to_message or message
    proses = await animate_proses(message, client.proses, langs)
    sukses = 0
    failed = 0

    if len(message.command) < 2:
        return await proses.edit(langs("react2_valid").format(client.gagal, message.text.split()[0]))

    task_id = ctx.task_manager.start_task(client.me.id)
    try:
        chat_id = message.chat.id
        emoji = message.text.split()[1]

        if emoji.lower() == "random":
            emoji = random.choice(RANDOM_EMOJIS)

        prefix = ubot_prefixes.get(client.me.id, DEFAULT_PREFIXES)

        await proses.edit(langs("running_tasks").format(client.proses, message.command[0], prefix[0], task_id))
        try:
            for user_id in ctx.session.get_list():
                c = ctx.session.get_session(user_id)
                if c:
                    message_id = reply.id
                    await asyncio.sleep(0.5)
                    await c.send_reaction(chat_id=chat_id, message_id=message_id, emoji=emoji)
                    sukses += 1
        except Exception:
            failed += 1
    except Exception as er:
        return await proses.edit(langs("error").format(client.gagal, str(er)))
    finally:
        ctx.task_manager.end_task(task_id, client.me.id)
    return await proses.edit(langs("react_result").format(client.sukses, chat_id, emoji, sukses, failed))


async def sangmata_cmd(client, message, langs):

    reply = message.reply_to_message
    proses = await animate_proses(message, client.proses, langs)
    try:
        if len(message.command) < 2 and not reply:
            return await message.edit_or_reply(langs("valid_user").format(client.gagal))
        if reply:
            user = reply.from_user.id
        else:
            target = message.text.split()[1]
            if target.startswith("@") or not target.isdigit():
                user = (await client.get_users(target)).id
            else:
                user = int(target)

        sg = "@SangMata_BOT"
        try:
            a = await client.send_message(sg, user)
            await asyncio.sleep(1)
            await a.delete()
        except Exception as e:
            return await proses.edit(f"**{client.gagal}{str(e)}**")
        async for respon in client.search_messages(a.chat.id):
            if respon.text is None:
                continue
            if not respon:
                return await message.edit_or_reply(langs("error").format(client.gagal, respon))
            elif respon:
                await message.edit_or_reply(f"{client.sukses} {respon.text}")
                break
        try:
            user_info = await client.resolve_peer(sg)
            return await client.invoke(raw.functions.messages.DeleteHistory(peer=user_info, max_id=0, revoke=True))
        except Exception:
            pass
    except Exception as er:
        return await message.edit_or_reply(langs("error").format(client.gagal, str(er)))


async def story_cmd(client, message, langs):

    proses = await animate_proses(message, client.proses, langs)
    if len(message.command) < 2:
        return await proses.edit(langs("story_usage").format(client.gagal))
    query = message.command[1]
    prefix = ubot_prefixes.get(client.me.id, DEFAULT_PREFIXES)
    try:
        if query == "cek":
            text = langs("story_cek").format(client.owner)
            async for story in client.get_all_stories():
                if story.from_user.id == client.me.id:
                    story_link = await client.export_story_link("me", story.id)
                    text += langs("story_cek_list").format(client.sukses, story.id, story_link)
            return await message.edit_or_reply(text, disable_web_page_preview=True)

        elif query == "del":
            if len(message.command) < 3:
                return await proses.edit(langs("story_del_usage").format(client.gagal, prefix[0]))
            story_id = message.text.split()[2]
            if not story_id.isnumeric():
                return await proses.edit(langs("give_number").format(client.gagal))
            await client.delete_stories(chat_id="me", story_ids=int(story_id))
            return await proses.edit(langs("story_del_sukses").format(client.sukses, story_id))

        elif query == "get":
            if len(message.command) < 3:
                return await proses.edit(langs("give_url_telegram").format(client.gagal))
            link = message.text.split()[2]
            if "/s/" not in link:
                return await proses.edit(langs("give_url_telegram").format(client.gagal))
            user, story_id = Tools.extract_story_link(link)
            story = await client.get_stories(user, story_id)
            await Tools.download_media(story, client, proses, message, True)
            return await proses.delete()

        elif query == "post":
            reply = message.reply_to_message
            if not reply or reply and not reply.media:
                return await proses.edit(langs("reply_media").format(client.gagal))
            kwargs = reply.photo.file_id or reply.video.file_id
            text = reply.caption or ""
            entities = reply.caption_entities or ""
            try:
                target = "me" if len(message.command) < 3 else message.text.split()[2]
                story = await client.send_story(
                    target,
                    kwargs,
                    caption=text,
                    caption_entities=entities,
                    pinned=True,
                )
                this = await client.export_story_link("me", story.id)
                return await proses.edit(
                    langs("story_post").format(client.sukses, this),
                    disable_web_page_preview=True,
                )
            except Exception as e:
                logger.error(f"Error: {traceback.format_exc()}")
                return await proses.edit(langs("error").format(client.gagal, str(e)))
        elif query == "copy":
            if len(message.command) < 3:
                return await proses.edit(langs("give_url_telegram").format(client.gagal))
            link = message.text.split()[2]
            if "/s/" not in link:
                return await proses.edit(langs("give_url_telegram").format(client.gagal))
            try:
                user, story_id = Tools.extract_story_link(link)
                story = await client.get_stories(user, story_id)
                if getattr(story, "video"):
                    file_id = story.video.file_id
                else:
                    file_id = story.photo.file_id
                True if getattr(story, "video") else False
                posted = await client.send_story(
                    chat_id="me",
                    media=file_id,
                    caption=story.caption,
                    caption_entities=story.caption_entities,
                    pinned=story.pinned,
                )
                this = await client.export_story_link("me", posted.id)
                return await proses.edit(
                    langs("story_post").format(client.sukses, this),
                    disable_web_page_preview=True,
                )
            except Exception as err:
                logger.error(f"Error: {traceback.format_exc()}")
                return await proses.edit(langs("error").format(client.gagal, str(err)))

        else:
            return await proses.edit(langs("story_usage").format(client.gagal))
    except Exception as err:
        return await message.edit_or_reply(langs("error").format(client.gagal, str(err)))


async def ignore_cmd(client, message, langs):
    data_module = await ctx.db.get_var(client.me.id, "IGNORE_MODULES") or []
    data_sudo = await ctx.db.get_var(client.me.id, "IGNORE_SUDO") or []
    if message.command[0] == "ignore":
        if len(message.command) < 3:
            if len(message.command) < 2:
                return await message.edit_or_reply(langs("ignore_valid").format(client.gagal))
            name = message.text.split(None, 1)[1]
            ada = next((n for n in HELPABLE if name.lower() == n), None)
            if ada is None:
                return await message.edit_or_reply(langs("ignore_plugins_none").format(client.gagal, name))
            if name.lower() in data_module:
                return await message.edit_or_reply(langs("plugins_already_dis").format(client.sukses, name))
            data_module.append(name.lower())
            await ctx.db.set_var(client.me.id, "IGNORE_MODULES", data_module)
            return await message.edit_or_reply(langs("disabled_plugins").format(client.sukses, name))

        elif len(message.command) > 2:
            if message.command[1] == "sudo":
                name = message.text.split(None, 2)[2]
                ada = next((n for n in HELPABLE if name.lower() == n), None)
                if ada is None:
                    return await message.edit_or_reply(langs("ignore_plugins_none").format(client.gagal, name))
                if name.lower() in data_sudo:
                    return await message.edit_or_reply(langs("plugins_sudo_already_dis").format(client.gagal, name))
                data_sudo.append(name.lower())
                await ctx.db.set_var(client.me.id, "IGNORE_SUDO", data_sudo)
                return await message.edit_or_reply(langs("disabled_plugins_sudo").format(client.gagal, name))
            return await message.edit_or_reply(langs("ignore_valid").format(client.gagal))
        else:
            return await message.edit_or_reply(langs("ignore_valid").format(client.gagal))

    elif message.command[0] == "reignore":
        if len(message.command) < 3:
            if len(message.command) < 2:
                return await message.edit_or_reply(langs("reignore_valid").format(client.gagal))
            name = message.text.split(None, 1)[1]
            ada = next((n for n in HELPABLE if name.lower() == n), None)
            if ada is None:
                return await message.edit_or_reply(langs("reignore_plugins_none").format(client.gagal, name))
            if name.lower() not in data_module:
                return await message.edit_or_reply(langs("plugins_already_en").format(client.sukses, name))
            data_module.remove(name.lower())
            await ctx.db.set_var(client.me.id, "IGNORE_MODULES", data_module)
            return await message.edit_or_reply(langs("enable_plugins").format(client.sukses, name))

        elif len(message.command) > 2:
            if message.command[1] == "sudo":
                name = message.text.split(None, 2)[2]
                ada = next((n for n in HELPABLE if name.lower() == n), None)
                if ada is None:
                    return await message.edit_or_reply(langs("reignore_plugins_none").format(client.gagal, name))
                if name.lower() not in data_sudo:
                    return await message.edit_or_reply(langs("plugins_sudo_already_en").format(client.gagal, name))
                data_sudo.remove(name.lower())
                await ctx.db.set_var(client.me.id, "IGNORE_SUDO", data_sudo)
                return await message.edit_or_reply(langs("enable_plugins_sudo").format(client.sukses, name))
            return await message.edit_or_reply(langs("reignore_valid").format(client.gagal))
        else:
            return await message.edit_or_reply(langs("reignore_valid").format(client.gagal))

    elif message.command[0] == "ignored":
        if len(message.command) < 2:
            if len(data_module) == 0:
                return await message.edit_or_reply(langs("ignore_empty").format(client.gagal))
            msg = langs("ignore_list")
            for count, name in enumerate(data_module, 1):
                msg += f"**{count}**. `{name}`\n"
            return await message.edit_or_reply(msg)
        else:
            if message.command[1] == "sudo":
                if len(data_sudo) == 0:
                    return await message.edit_or_reply(langs("ignore_sudo_empty").format(client.gagal))
                msg = langs("ignore_sudo_list")
                for count, name in enumerate(data_sudo, 1):
                    msg += f"**{count}**. `{name}`\n"
                return await message.edit_or_reply(msg)
