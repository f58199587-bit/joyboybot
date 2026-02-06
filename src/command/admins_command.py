import asyncio
import os

from pyrogram import enums
from pyrogram.errors import (
    AdminRankEmojiNotAllowed,
    FloodPremiumWait,
    FloodWait,
    PeerIdInvalid,
    UsernameInvalid,
    UsernameNotOccupied,
)
from pyrogram.types import ChatPermissions, ChatPrivileges

from src.config import DEFAULT_PREFIXES, DEVS, ubot_prefixes
from src.helpers import animate_proses


async def admin_check(message, user_id):
    c = message._client
    status = (await c.get_chat_member(message.chat.id, user_id)).status
    admins = [enums.ChatMemberStatus.ADMINISTRATOR, enums.ChatMemberStatus.OWNER]
    if status not in admins:
        return False
    return True


async def staff_cmd(client, message, langs):

    ARROW_START = " ➜ "
    ARROW_END = " ╰➤ "

    chat = message.chat
    uname = chat.username or chat.id
    chat_link = (
        f"<a href='t.me/{uname}'>{chat.title}</a>" if chat.username else f"<a href='{message.link}'>{chat.title}</a>"
    )

    owner = []
    co_founder = []
    admin = []
    bot = []

    pros = await animate_proses(message, client.proses, langs)
    await asyncio.sleep(1)

    async for dia in client.get_chat_members(chat.id):
        user = dia.user
        ijin = dia.privileges
        status = dia.status
        title = dia.custom_title
        botol = user.is_bot
        mention = f"<a href=tg://user?id={user.id}>{user.first_name or ''} {user.last_name or ''}</a>"

        if (
            status == enums.ChatMemberStatus.ADMINISTRATOR
            and ijin.can_promote_members
            and ijin.can_manage_chat
            and ijin.can_delete_messages
            and ijin.can_manage_video_chats
            and ijin.can_restrict_members
            and ijin.can_change_info
            and ijin.can_invite_users
            and ijin.can_pin_messages
            and not botol
        ):
            if title:
                co_founder.append(f"{ARROW_START}{mention} <u>as</u> <i>{title}</i>")
            else:
                co_founder.append(f"{ARROW_START}{mention} <u>as</u> <i>Co-Founder</i>")
        elif status == enums.ChatMemberStatus.ADMINISTRATOR and not botol:
            if title:
                admin.append(f"{ARROW_START}{mention} <u>as</u> <i>{title}</i>")
            else:
                admin.append(f"{ARROW_START}{mention} <u>as</u> <i>Admin</i>")
        elif status == enums.ChatMemberStatus.OWNER:
            if title:
                owner.append(f"{ARROW_START}{mention} <u>as</u> <i>{title}</i>")
            else:
                owner.append(f"{ARROW_START}{mention} <u>as</u> <i>Founder</i>")
        elif botol:
            if title:
                bot.append(f"{ARROW_START}{mention} <u>as</u> <i>{title}</i>")
            else:
                bot.append(f"{ARROW_START}{mention} <u>as</u> <i>Bot Admin</i>")

    result = f"<b>Administrator in {chat_link}</b>\n\n\n"

    if owner:
        on = owner[-1].replace(ARROW_START, ARROW_END)
        owner.pop(-1)
        owner.append(on)
        result += "<b>👑 Founder : </b>\n" + "\n".join(owner) + "\n\n"

    if co_founder:
        cof = co_founder[-1].replace(ARROW_START, ARROW_END)
        co_founder.pop(-1)
        co_founder.append(cof)
        result += "<b>👨🏻‍💻 Co-Founder : </b>\n" + "\n".join(co_founder) + "\n\n"

    if admin:
        adm = admin[-1].replace(ARROW_START, ARROW_END)
        admin.pop(-1)
        admin.append(adm)
        result += "<b>🧑🏻‍💻 Admin : </b>\n" + "\n".join(admin) + "\n\n"

    if bot:
        botak = bot[-1].replace(ARROW_START, ARROW_END)
        bot.pop(-1)
        bot.append(botak)
        result += "<b>🤖 Bots : </b>\n" + "\n".join(bot) + "\n"

    # Kirim hasil
    photo_path = None
    if message.chat.photo:
        try:
            photo_path = await client.download_media(message.chat.photo.big_file_id)
            await message.reply_photo(
                photo=photo_path,
                caption=result,
            )
            return await pros.delete()
        except Exception:
            await pros.edit(result, disable_web_page_preview=True)
    else:
        await pros.edit(result, disable_web_page_preview=True)

    if photo_path and os.path.exists(photo_path):
        os.remove(photo_path)


async def purgeme_cmd(client, message, langs):

    if len(message.command) != 2:
        return await message.delete()
    n = message.reply_to_message if message.reply_to_message else message.text.split(None, 1)[1].strip()
    if not n.isnumeric():
        return await message.delete()
    n = int(n)
    if n < 1:
        return await message.delete()
    chat_id = message.chat.id
    message_ids = [
        message.id
        async for message in client.search_messages(
            chat_id,
            from_user=int(message.from_user.id),
            limit=n,
        )
    ]
    if not message_ids:
        return
    to_delete = [message_ids[i : i + 999] for i in range(0, len(message_ids), 999)]
    for hundred_messages_or_less in to_delete:
        return await client.delete_messages(
            chat_id=chat_id,
            message_ids=hundred_messages_or_less,
            revoke=True,
        )


async def purge_cmd(client, message, langs):
    rep = message.reply_to_message
    if not rep:
        return await message.delete()

    chat_id = message.chat.id
    try:
        start_id = rep.id
        end_id = message.id
        message_ids = list(range(start_id, end_id))
        for i in range(0, len(message_ids), 100):
            await client.delete_messages(chat_id=chat_id, message_ids=message_ids[i : i + 100], revoke=True)
    except Exception:
        await message.delete()
    finally:
        await message.delete()


async def kick_cmd(client, message, langs):

    reply = message.reply_to_message
    try:
        target = reply.from_user.id if reply else message.text.split()[1].strip()
    except (AttributeError, IndexError):
        return await message.edit_or_reply(
            langs("valid_user").format(client.gagal),
        )

    try:
        user = await client.get_users(target)
    except (PeerIdInvalid, KeyError, UsernameInvalid, UsernameNotOccupied, IndexError):
        return await message.edit_or_reply(langs("need_meet").format(client.gagal))

    mention = user.mention
    user_id = user.id
    if user_id == client.me.id or user_id in DEVS:
        return await message.edit_or_reply(langs("go_heal").format(client.gagal))

    msg = langs("kick").format(client.warn, mention)
    if message.command[0][0] == "d":
        if message.reply_to_message:
            await message.reply_to_message.delete()
    try:
        await message.chat.ban_member(user_id)
    except Exception as er:
        return await message.edit_or_reply(langs("error").format(client.gagal, str(er)))
    teks = await message.edit_or_reply(msg)
    await asyncio.sleep(1)
    await teks.delete()
    return await message.chat.unban_member(user_id)


async def ban_cmd(client, message, langs):

    reply = message.reply_to_message
    try:
        target = reply.from_user.id if reply else message.text.split()[1]
    except (AttributeError, IndexError):
        return await message.edit_or_reply(langs("valid_user").format(client.gagal))
    try:
        user = await client.get_users(target)
    except (PeerIdInvalid, KeyError, UsernameInvalid, UsernameNotOccupied, IndexError):
        return await message.edit_or_reply(langs("need_meet").format(client.gagal))
    mention = user.mention
    user_id = user.id
    if user_id == client.me.id or user_id in DEVS:
        return await message.edit_or_reply(langs("go_heal").format(client.gagal))

    if message.command[0] == "unban":
        try:
            await message.chat.unban_member(user_id)
        except Exception as er:
            return await message.edit_or_reply(langs("error").format(client.gagal, str(er)))
        teks = await message.edit_or_reply(langs("unban").format(client.sukses, mention))
        await asyncio.sleep(1)
        return await teks.delete()
    else:
        msg = langs("ban").format(client.block, mention)
        if message.command[0][0] == "d":
            if message.reply_to_message:
                await message.reply_to_message.delete()
        try:
            await message.chat.ban_member(user_id)
        except Exception as er:
            return await message.edit_or_reply(f"{client.gagal}**ERROR:** {str(er)}")
        teks = await message.edit_or_reply(msg)
        await asyncio.sleep(1)
        return await teks.delete()


async def del_cmd(client, message, langs):
    await message.delete()
    try:
        return await message.reply_to_message.delete()
    except Exception:
        return


async def pin_cmd(client, message, langs):
    if not message.reply_to_message:
        return await message.edit_or_reply(langs("reply_needed").format(client.gagal))
    r = message.reply_to_message
    if message.command[0][0] == "u":
        await r.unpin()
        return await message.edit_or_reply(
            langs("unpin").format(client.sukses, r.link),
            disable_web_page_preview=True,
        )
    if message.chat.type == enums.ChatType.PRIVATE:
        await r.pin(disable_notification=False, both_sides=True)
    else:
        await r.pin(
            disable_notification=False,
        )
    return await message.edit_or_reply(
        langs("pin").format(client.sukses, r.link),
        disable_web_page_preview=True,
    )


async def mute_cmd(client, message, langs):

    reply = message.reply_to_message
    try:
        target = reply.from_user.id if reply else message.text.split()[1]
    except (AttributeError, IndexError):
        return await message.edit_or_reply(
            langs("valid_user").format(client.gagal),
        )
    try:
        user = await client.get_users(target)
    except (PeerIdInvalid, KeyError, UsernameInvalid, UsernameNotOccupied, IndexError):
        return await message.edit_or_reply(langs("need_meet").format(client.gagal))
    mention = user.mention
    user_id = user.id
    if user_id == client.me.id or user_id in DEVS:
        return await message.edit_or_reply(langs("go_heal").format(client.gagal))

    if message.command[0] == "unmute":
        try:
            await message.chat.unban_member(user_id)
            teks = await message.edit_or_reply(langs("unmute").format(client.sukses, mention))
            await asyncio.sleep(1)
            return await teks.delete()
        except Exception as er:
            return await message.edit_or_reply(langs("error").format(client.gagal, str(er)))
    else:
        msg = langs("mute").format(client.block, mention)
        if message.command[0][0] == "d":
            if message.reply_to_message:
                await message.reply_to_message.delete()
        try:
            await message.chat.restrict_member(user_id, permissions=ChatPermissions())
            teks = await message.edit_or_reply(msg)
            await asyncio.sleep(1)
            return await teks.delete()
        except Exception as er:
            return await message.edit_or_reply(langs("error").format(client.gagal, str(er)))


async def zombies_cmd(client, message, langs):

    chat_id = message.chat.id
    deleted_users = []
    banned_users = 0
    failed = 0
    mt = await animate_proses(message, client.proses, langs)

    async for i in client.get_chat_members(chat_id):
        if i.user.is_deleted:
            deleted_users.append(i.user.id)
    if len(deleted_users) > 0:
        for deleted_user in deleted_users:
            try:
                await message.chat.ban_member(deleted_user)
                banned_users += 1
            except (FloodWait, FloodPremiumWait) as e:
                await asyncio.sleep(e.value)
                await mt.edit(langs("floodwait").format(client.gagal, str(e.value)))
            except Exception:
                failed += 1
        return await mt.edit(langs("ban_ghosts").format(client.sukses, banned_users, failed))
    else:
        return await mt.edit(langs("no_ghosts").format(client.sukses))


async def report_cmd(client, message, langs):

    if not message.reply_to_message:
        return await message.edit_or_reply(langs("reply_needed").format(client.gagal))

    reply = message.reply_to_message
    reply_id = reply.from_user.id if reply.from_user else reply.sender_chat.id
    user_id = message.from_user.id if message.from_user else message.sender_chat.id
    if reply_id == user_id:
        return await message.edit_or_reply(langs("reply_member").format(client.gagal))

    list_of_admins = await admin_check(message, user_id)
    linked_chat = (await client.get_chat(message.chat.id)).linked_chat
    if linked_chat is not None:
        if list_of_admins is True and reply_id == message.chat.id or reply_id == linked_chat.id:
            return await message.edit_or_reply(langs("reply_member").format(client.gagal))
    else:
        if list_of_admins is True and reply_id == message.chat.id:
            return await message.edit_or_reply(langs("reply_member").format(client.gagal))

    user_mention = reply.from_user.mention if reply.from_user else reply.sender_chat.title
    text = langs("reported").format(client.warn, user_mention)
    admin_data = [
        i async for i in client.get_chat_members(chat_id=message.chat.id, filter=enums.ChatMembersFilter.ADMINISTRATORS)
    ]
    for admin in admin_data:
        if admin.user.is_bot or admin.user.is_deleted:
            continue
        text += f"[\u2063](tg://user?id={admin.user.id})"
    return await message.reply_to_message.reply_text(text)


async def promote_cmd(client, message, langs):

    command = message.command[0]

    reply = message.reply_to_message
    try:
        target = reply.from_user.id if reply else message.text.split()[1]
    except (AttributeError, IndexError):
        return await message.edit_or_reply(
            langs("valid_user").format(client.gagal),
        )
    try:
        user = await client.get_users(target)
    except (PeerIdInvalid, KeyError, UsernameInvalid, UsernameNotOccupied, IndexError):
        return await message.edit_or_reply(langs("need_meet").format(client.gagal))
    user_id = user.id
    if user_id == client.me.id:
        return await message.edit_or_reply(langs("reply_member").format(client.gagal))

    # Check admin rights
    if command == "demote":
        is_admin = await admin_check(message, user_id)
        if not is_admin:
            return await message.edit_or_reply(langs("is_member").format(client.gagal))

    try:
        if message.chat.type in [
            enums.ChatType.FORUM,
            enums.ChatType.SUPERGROUP,
            enums.ChatType.GROUP,
        ]:
            if len(message.text.split()) >= 3 and not message.reply_to_message:
                title = " ".join(message.text.split()[2:16])
            elif len(message.text.split()) >= 2 and message.reply_to_message:
                title = " ".join(message.text.split()[1:16])
            else:
                title = f"{user.first_name}"
            if command in ["promote", "fullpromote"]:
                if command == "fullpromote":
                    privileges = await client.get_privileges(message.chat.id, client.me.id)
                else:
                    privileges = ChatPrivileges(
                        can_manage_chat=True,
                        can_delete_messages=True,
                        can_manage_video_chats=True,
                        can_restrict_members=True,
                        can_invite_users=True,
                        can_pin_messages=True,
                    )
                try:
                    await client.promote_chat_member(
                        chat_id=message.chat.id,
                        user_id=user_id,
                        privileges=privileges,
                        title=title,
                    )
                except AdminRankEmojiNotAllowed:
                    await client.promote_chat_member(
                        chat_id=message.chat.id,
                        user_id=user_id,
                        privileges=privileges,
                        title="Anak Kambing",
                    )
                return await message.edit_or_reply(
                    langs("promote").format(client.sukses, user.mention),
                )

            else:  # demote
                await client.promote_chat_member(
                    chat_id=message.chat.id,
                    user_id=user_id,
                    privileges=ChatPrivileges(
                        can_change_info=False,
                        can_invite_users=False,
                        can_delete_messages=False,
                        can_restrict_members=False,
                        can_pin_messages=False,
                        can_promote_members=False,
                        can_manage_chat=False,
                        can_manage_video_chats=False,
                    ),
                )
                return await message.edit_or_reply(
                    langs("demote").format(client.sukses, user.mention),
                )
    except Exception as er:
        return await message.edit_or_reply(langs("error").format(client.gagal, str(er)))


async def group_cmd(client, message, langs):

    prefix = next(iter(ubot_prefixes.get(client.me.id, DEFAULT_PREFIXES)))

    if len(message.text.split()) == 1 and not message.reply_to_message:
        return await message.edit_or_reply(langs("valid_command").format(client.gagal))

    command = message.command[0]

    try:
        if command == "group":
            return await handle_group_command(client, message, prefix, langs)
        elif command == "title":
            return await handle_title_command(client, message, prefix, langs)
        else:
            return await message.edit_or_reply(
                langs("valid_command").format(client.gagal),
            )
    except Exception as e:
        return await message.edit_or_reply(langs("error").format(client.gagal, str(e)))


async def handle_group_command(client, message, prefix, langs):
    if len(message.command) < 2:
        return await message.edit_or_reply(
            langs("group_desc").format(client.gagal, prefix),
        )

    query = message.command[1]
    valid_queries = ["desc", "title", "media"]

    if query not in valid_queries:
        return await message.edit_or_reply(
            langs("group_desc").format(client.gagal, prefix),
        )

    reply = message.reply_to_message
    content = None

    if query in ["desc", "title"]:
        if reply:
            content = reply.text or reply.caption
        elif len(message.command) > 2:
            content = message.text.split(None, 2)[2]

        if not content:
            return await message.edit_or_reply(
                langs("group_desc").format(client.gagal, prefix),
            )
        if query == "desc":
            await message.chat.set_description(content)
            return await message.edit_or_reply(
                langs("desc_changed").format(client.sukses, content),
            )
        else:  # title
            await message.chat.set_title(content)
            return await message.edit_or_reply(
                langs("title_changed").format(client.sukses, content),
            )

    else:  # media
        if not reply or not (reply.photo or reply.video):
            return await message.edit_or_reply(langs("reply_media").format(client.gagal))

        media = reply.photo or reply.video
        kwargs = {"photo": media.file_id} if reply.photo else {"video": media.file_id}
        await client.set_chat_photo(message.chat.id, **kwargs)
        return await message.edit_or_reply(
            langs("media_changed").format(client.sukses),
            disable_web_page_preview=True,
        )


async def handle_title_command(client, message, prefix, langs):
    reply = message.reply_to_message
    user_id = None
    title = None
    if reply:
        user_id = reply.from_user.id
        if len(message.command) > 1:
            title = message.text.split(None, 1)[1]
    elif len(message.command) > 2:
        user_id = message.text.split()[1]
        title = message.text.split(None, 2)[2]

    if not all([user_id, title]):
        return await message.edit_or_reply(
            langs("need_user_title").format(client.gagal, prefix),
        )

    try:
        user = await client.get_users(user_id)
        current_title = (await client.get_chat_member(message.chat.id, user.id)).custom_title
        mention = user.mention
        await client.set_administrator_title(message.chat.id, user.id, title)
        return await message.edit_or_reply(
            langs("user_title_set").format(client.sukses, mention, current_title, title),
        )
    except Exception as e:
        return await message.edit_or_reply(langs("error").format(client.gagal, str(e)))
