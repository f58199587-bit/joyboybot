import asyncio
import random

from pyrogram import enums, raw
from pyrogram.enums import ChatMembersFilter
from pyrogram.errors import (
    ChatAdminRequired,
    ChatNotModified,
    FloodPremiumWait,
    FloodWait,
    PeerFlood,
    PeerIdInvalid,
    RPCError,
    UserAlreadyParticipant,
    UserDeactivated,
    UsernameInvalid,
    UsernameNotOccupied,
    UserNotMutualContact,
    UserPrivacyRestricted,
)
from pyrogram.types import ChatPermissions

from src.config import BLACKLIST_GCAST, DEFAULT_PREFIXES, DEVS, ctx, ubot_prefixes
from src.helpers import ButtonUtils, animate_proses

LOCK_TYPES = {
    "msg": {"attr": "can_send_messages", "perm": "messages"},
    "media": {
        "attr": "can_send_media_messages",
        "perm": "audios, documents, photos, videos, video notes, voice notes",
    },
    "stickers": {"attr": "can_send_stickers", "perm": "stickers"},
    "gifs": {"attr": "can_send_gifs", "perm": "gifs"},
    "games": {"attr": "can_send_games", "perm": "games"},
    "inline": {"attr": "can_send_inline", "perm": "inline bots"},
    "webprev": {"attr": "can_add_web_page_previews", "perm": "web page previews"},
    "polls": {"attr": "can_send_polls", "perm": "polls"},
    "info": {"attr": "can_change_info", "perm": "info"},
    "invite": {"attr": "can_invite_users", "perm": "invite"},
    "pin": {"attr": "can_pin_messages", "perm": "pin"},
    "topic": {"attr": "can_manage_topics", "perm": "topic"},
    "audio": {"attr": "can_send_audios", "perm": "audio"},
    "document": {"attr": "can_send_docs", "perm": "document"},
    "photo": {"attr": "can_send_photos", "perm": "photo"},
    "plain": {"attr": "can_send_plain", "perm": "plain"},
    "video_note": {"attr": "can_send_roundvideos", "perm": "video note"},
    "video": {"attr": "can_send_videos", "perm": "video"},
    "voice": {"attr": "can_send_voices", "perm": "voice"},
}


async def _handle_permission(client, message, action_type, langs):
    prefix = ubot_prefixes.get(client.me.id, DEFAULT_PREFIXES)[0]
    if len(message.command) < 2:
        return await message.edit_or_reply(langs("lock_need_type").format(client.gagal, action_type))

    perm_type = message.text.split(None, 1)[1].lower()
    chat_id = message.chat.id

    if not perm_type:
        return await message.edit_or_reply(langs("lock_need_type").format(client.gagal, action_type))

    if perm_type not in LOCK_TYPES and perm_type != "all":
        return await message.edit_or_reply(
            langs("lock_invalid_type").format(client.gagal, action_type, perm_type, prefix, action_type),
        )

    action_text = (
        langs("unlocked").format(client.sukses) if action_type == "unlock" else langs("locked").format(client.gagal)
    )

    if perm_type == "all":
        try:
            all_perms = action_type == "unlock"
            await client.set_chat_permissions(chat_id, ChatPermissions(all_perms=all_perms))
            return await message.edit_or_reply(
                langs("lock_msg_all").format(action_text),
            )
        except ChatAdminRequired:
            return await message.edit_or_reply(langs("only_admins").format(client.gagal))
        except ChatNotModified:
            return await message.edit_or_reply(
                langs("lock_msg_all").format(action_text),
            )

    lock_config = LOCK_TYPES[perm_type]
    perm_name = lock_config["perm"]

    new_value = action_type == "unlock"

    try:
        perm_kwargs = {lock_config["attr"]: new_value}
        await client.set_chat_permissions(chat_id, ChatPermissions(**perm_kwargs))
        return await message.edit_or_reply(
            langs("lock_changed").format(action_text, perm_name),
        )
    except ChatAdminRequired:
        return await message.edit_or_reply(langs("only_admins").format(client.gagal))
    except ChatNotModified:
        return await message.edit_or_reply(
            langs("lock_changed").format(action_text, perm_name),
        )


async def lockunlock_cmd(client, message, langs):
    command = message.command[0]
    if command == "lock":
        return await _handle_permission(client, message, "lock", langs)
    elif command == "unlock":
        return await _handle_permission(client, message, "unlock", langs)


async def locktypes_cmd(client, message, langs):
    return await message.edit_or_reply(langs("lock_types"))


async def locks_cmd(client, message, langs):

    chkmsg = await animate_proses(message, client.proses, langs)
    v_perm = message.chat.permissions

    def convert_to_emoji(val: bool):
        if val:
            return f"{client.sukses}"
        return f"{client.gagal}"

    vmsg = convert_to_emoji(v_perm.can_send_messages)
    vmedia = convert_to_emoji(v_perm.can_send_media_messages)
    vwebprev = convert_to_emoji(v_perm.can_add_web_page_previews)
    vstickers = convert_to_emoji(v_perm.can_send_stickers)
    vpolls = convert_to_emoji(v_perm.can_send_polls)
    vinfo = convert_to_emoji(v_perm.can_change_info)
    vinvite = convert_to_emoji(v_perm.can_invite_users)
    vpin = convert_to_emoji(v_perm.can_pin_messages)

    vgifs = convert_to_emoji(v_perm.can_send_gifs)
    vgames = convert_to_emoji(v_perm.can_send_games)
    vinline = convert_to_emoji(v_perm.can_send_inline)
    vtopic = convert_to_emoji(v_perm.can_manage_topics)
    vaudio = convert_to_emoji(v_perm.can_send_audios)
    vdocument = convert_to_emoji(v_perm.can_send_docs)
    vphoto = convert_to_emoji(v_perm.can_send_photos)
    vplain = convert_to_emoji(v_perm.can_send_plain)
    vvideo_note = convert_to_emoji(v_perm.can_send_roundvideos)
    vvideo = convert_to_emoji(v_perm.can_send_videos)
    vvoice = convert_to_emoji(v_perm.can_send_voices)
    if v_perm is not None:
        try:
            permission_view_str = langs("lock_show_perm").format(
                client.warn,
                vtopic,
                vwebprev,
                vinfo,
                vinvite,
                vpin,
                vmsg,
                vmedia,
                vstickers,
                vpolls,
                vgifs,
                vgames,
                vinline,
                vaudio,
                vdocument,
                vphoto,
                vplain,
                vvideo_note,
                vvideo,
                vvoice,
            )
            return await chkmsg.edit_text(permission_view_str)

        except RPCError as e_f:
            return await message.reply_text(langs("error").format(client.gagal, str(e_f)))


async def getmute_cmd(client, message, langs):

    output = ""
    msg = await animate_proses(message, client.proses, langs)

    async for dialog in client.get_dialogs():
        if dialog.chat.type in (enums.ChatType.GROUP, enums.ChatType.SUPERGROUP):
            try:
                member = await client.get_chat_member(dialog.chat.id, client.me.id)
                if member.status == enums.ChatMemberStatus.RESTRICTED:
                    chat = await client.get_chat(dialog.chat.id)
                    output += f"{chat.title} | [`{chat.id}`]\n"
            except Exception:
                continue

    if output:
        text = langs("getmute_list").format(client.warn, output)
    else:
        text = langs("getmute_empty").format(client.gagal)

    return await msg.edit(text)


async def joinchatlist(client, message, link, _):
    msg = await message.edit_or_reply(f"{client.proses}Menganalisis Addlist...")

    try:
        slug = link.split("addlist/")[1].split("/")[0].split("?")[0]
        check = await client.invoke(raw.functions.chatlists.CheckChatlistInvite(slug=slug))

        already_joined = set(getattr(check, "already_joined_chat_ids", []))

        public_chats = []
        private_peers = []

        for chat in check.chats:
            if chat.id in already_joined:
                continue

            if hasattr(chat, "username") and chat.username:
                public_chats.append(chat.username)
            else:
                try:
                    if isinstance(chat, raw.types.Channel):
                        private_peers.append(
                            raw.types.InputPeerChannel(channel_id=chat.id, access_hash=chat.access_hash)
                        )
                    elif isinstance(chat, raw.types.Chat):
                        private_peers.append(raw.types.InputPeerChat(chat_id=chat.id))
                    elif isinstance(chat, raw.types.User):
                        private_peers.append(raw.types.InputPeerUser(user_id=chat.id, access_hash=chat.access_hash))
                except:
                    continue

        if not public_chats and not private_peers:
            await msg.edit("✅ Anda sudah bergabung dengan semua chat di list ini.")
        else:
            status_text = f"📊 **Status Join:**\n"
            joined_count = 0

            if public_chats:
                await msg.edit(f"🚀 Joining {len(public_chats)} chat publik secara manual...")
                for username in public_chats:
                    try:
                        await client.join_chat(username)
                        joined_count += 1
                        await asyncio.sleep(1)
                    except Exception as e:
                        print(f"Gagal join {username}: {e}")
                status_text += f"• Publik: {len(public_chats)} chat\n"

            if private_peers:
                await msg.edit(f"🚀 Joining {len(private_peers)} chat privat via folder...")
                try:
                    await client.invoke(raw.functions.chatlists.JoinChatlistInvite(slug=slug, peers=private_peers))
                    joined_count += len(private_peers)
                    status_text += f"• Privat: {len(private_peers)} chat\n"
                except Exception as e:
                    status_text += f"• Privat: Gagal ({e})\n"

            res_filters = await client.invoke(raw.functions.messages.GetDialogFilters())
            all_filters = getattr(res_filters, "filters", [])

            target_id = None
            title_to_find = getattr(check, "title", None)

            for f in all_filters:
                if isinstance(f, raw.types.DialogFilterChatlist):
                    if title_to_find and getattr(f, "title", "") == title_to_find:
                        target_id = f.id
                        break

            if target_id is None:
                chatlist_filters = [f for f in all_filters if isinstance(f, raw.types.DialogFilterChatlist)]
                if chatlist_filters:
                    target_id = max(chatlist_filters, key=lambda x: x.id).id

            if target_id is not None:
                await client.invoke(raw.functions.messages.UpdateDialogFilter(id=target_id, filter=None))
                status_text += "• Folder: Dihapus"
            else:
                status_text += "• Folder: Tidak ditemukan/Gagal hapus"

            await msg.edit(f"✅ **Selesai!**\n\n{status_text}\nTotal Join: {joined_count}")

    except Exception as e:
        await msg.edit(f"❌ Error Fatal: {str(e)}")


async def join_cmd(client, message, langs):

    proses = await animate_proses(message, client.proses, langs)
    replied = message.reply_to_message
    if replied:
        links = client.extract_links(replied.text or replied.caption or "")
        if not links:
            return await proses.edit(langs("no_link_found").format(client.gagal))
        for link in links:
            if "/addlist/" in link:
                await proses.delete()
                return await joinchatlist(client, message, link, langs)
        total = len(links)
        joined_count = 0
        already_in_count = 0
        failed_count = 0

        for i, x in enumerate(links):
            try:
                await proses.edit(langs("join_progres").format(client.proses, i + 1, total, x))
                await client.join_chat(x)
                joined_count += 1
                await asyncio.sleep(60)

            except UserAlreadyParticipant:
                already_in_count += 1
                await asyncio.sleep(5)

            except FloodWait as e:
                wait_time = e.value + 5
                await asyncio.sleep(wait_time)
                try:
                    await client.join_chat(x)
                    joined_count += 1
                    await asyncio.sleep(60)

                except UserAlreadyParticipant:
                    already_in_count += 1
                    await asyncio.sleep(5)

                except Exception:
                    failed_count += 1
                    await asyncio.sleep(10)

            except Exception:
                failed_count += 1
                await asyncio.sleep(10)

        summary = langs("sukses_join_group_batch").format(client.sukses, joined_count, already_in_count, failed_count)
        return await proses.edit(summary)

    else:
        if len(message.command) < 2:
            return await proses.edit(langs("valid_inviteall").format(client.gagal, message.text.split()[0]))

        link = message.text.split()[1]
        if "addlist" in link:
            await proses.delete()
            return await joinchatlist(client, message, link, langs)
        try:
            await client.join_chat(link)
        except Exception as er:
            return await proses.edit(langs("error").format(client.gagal, str(er)))
        return await proses.edit(langs("sukses_join_group").format(client.sukses))


async def kickme_cmd(client, message, langs):
    chat_id = message.chat.id if len(message.command) < 2 else message.text.split()[1]
    status = None
    if chat_id in BLACKLIST_GCAST:
        return await message.delete()
    try:
        chat_id = int(chat_id)
    except ValueError:
        chat_id = str(chat_id)
    try:
        chat_member = await client.get_chat_member(chat_id, "me")
        if chat_member.status == enums.ChatMemberStatus.ADMINISTRATOR:
            status = "admin"
        elif chat_member.status == enums.ChatMemberStatus.OWNER:
            status = "owner"
        elif chat_member.status == enums.ChatMemberStatus.MEMBER:
            status = "member"
    except Exception as er:
        return await message.edit_or_reply(langs("error").format(client.gagal, str(er)))
    if status in ["admin", "owner"]:
        return await message.delete()
    else:
        return await client.leave_chat(chat_id)


async def leave_cmd(client, message, langs):

    proses = await animate_proses(message, client.proses, langs)
    no_leave = await ctx.db.get_list_from_var(client.me.id, "NO_LEAVE")
    no_leave.append(-1001818398503)
    no_leave.append(-1001537280879)
    if len(message.command) < 2 and message.command not in [
        "group",
        "channel",
        "global",
        "mute",
    ]:
        return await proses.edit(langs("valid_leave_command").format(client.gagal, message.text.split()[0]))
    command = message.text.split()[1]
    if command == "mute":
        sukses = await leave_mute(client)
        return await proses.edit(langs("leave_mute_sukses").format(client.sukses, sukses))
    sukses = 0
    arg = 0
    chats = await client.get_chat_id(command)
    for chat in chats:
        if chat in no_leave:
            continue
        try:
            chat_info = await client.get_chat_member(chat, "me")
            user_status = chat_info.status
            if user_status not in (
                enums.ChatMemberStatus.OWNER,
                enums.ChatMemberStatus.ADMINISTRATOR,
            ):
                sukses += 1
                await client.leave_chat(chat)
        except (FloodWait, FloodPremiumWait) as e:
            await asyncio.sleep(e)
            await client.leave_chat(chat)
            sukses += 1
        except Exception:
            arg += 1
    return await proses.edit(
        langs("leave_command_sukses").format(client.sukses, command, sukses, arg),
    )


async def bl_leave(client, message, langs):

    proses = await animate_proses(message, client.proses, langs)
    target = message.command[1] if len(message.command) > 1 else message.chat.id
    blacklist = await ctx.db.get_list_from_var(client.me.id, "NO_LEAVE")
    try:
        chat = await client.get_chat(target)
    except Exception:
        return await proses.delete()
    chat_id = chat.id
    if chat_id in blacklist:
        return await proses.edit(langs("isbl_leave").format(client.sukses, chat_id))
    await ctx.db.add_to_var(client.me.id, "NO_LEAVE", chat_id)
    return await proses.edit(langs("bl_leave_added").format(client.sukses, chat_id))


async def unbl_leave(client, message, langs):

    proses = await animate_proses(message, client.proses, langs)
    target = message.command[1] if len(message.command) > 1 else message.chat.id
    blacklist = await ctx.db.get_list_from_var(client.me.id, "NO_LEAVE")
    try:
        chat = await client.get_chat(target)
    except Exception:
        return await proses.delete()
    chat_id = chat.id
    if chat_id not in blacklist:
        return await proses.edit(langs("notbl_leave").format(client.gagal, chat_id))
    await ctx.db.remove_from_var(client.me.id, "NO_LEAVE", chat_id)
    return await proses.edit(langs("bl_leave_delete").format(client.sukses, chat_id))


async def getbl_leave(client, message, langs):

    proses = await animate_proses(message, client.proses, langs)
    listbc = await ctx.db.get_list_from_var(client.me.id, "NO_LEAVE")
    if not listbc:
        return await proses.edit(langs("bl_leave_empty").format(client.gagal))
    msg = langs("bl_leave_list").format(client.warn)
    for num, x in enumerate(listbc, 1):
        try:
            get = await client.get_chat(x)
            msg += f"{num}. {get.title} - {get.id}\n"
        except Exception:
            msg += f"{num}. {x}\n"
    return await proses.edit(msg)


async def cleardb_leave(client, message, langs):
    proses = await animate_proses(message, client.proses, langs)
    get_bls = await ctx.db.get_list_from_var(client.me.id, "NO_LEAVE")
    if not get_bls:
        return await proses.edit(langs("bl_leave_empty").format(client.gagal))
    for x in get_bls:
        await ctx.db.remove_from_var(client.me.id, "NO_LEAVE", x)
    return await proses.edit(langs("bl_leave_all").format(client.sukses))


async def leave_mute(client):
    sukses = 0
    async for dialog in client.get_dialogs():
        if dialog.chat.type in (enums.ChatType.GROUP, enums.ChatType.SUPERGROUP):
            try:
                member = await client.get_chat_member(dialog.chat.id, client.me.id)
                if member.status == enums.ChatMemberStatus.RESTRICTED:
                    sukses += 1
                    await client.leave_chat(dialog.chat.id)
            except (FloodWait, FloodPremiumWait) as e:
                await asyncio.sleep(e)
                await client.leave_chat(dialog.chat.id)
                sukses += 1
            except Exception:
                continue
    return sukses


async def cc_cmd(client, message, langs):

    reply = message.reply_to_message
    if reply and reply.sender_chat and reply.sender_chat != message.chat.id:
        aan = await message.edit_or_reply(langs("valid_user").format(client.gagal))
        await asyncio.sleep(0.5)
        return await aan.delete()
    if len(message.command) == 2:
        user = message.text.split(None, 1)[1]
    elif len(message.command) == 1 and reply:
        user = message.reply_to_message.from_user.id
    else:
        aa = await message.edit_or_reply(langs("valid_user").format(client.gagal))
        await asyncio.sleep(0.5)
        return await aa.delete()
    try:
        return await client.delete_user_history(message.chat.id, user)
    except Exception:
        pass


async def endchat_cmd(client, message, langs):

    reply = message.reply_to_message

    proses = await animate_proses(message, client.proses, langs)
    query = ["bot", "private", "all"]
    if len(message.command) < 2 and not reply:
        return await proses.edit(langs("valid_user").format(client.gagal))
    if len(message.command) == 1 and reply:
        who = reply.from_user.id
        try:
            info = await client.resolve_peer(who)
            await client.invoke(raw.functions.messages.DeleteHistory(peer=info, max_id=0, revoke=True))
        except PeerIdInvalid:
            pass
        return await proses.edit(langs("endchat_done").format(client.sukses, who))
    elif message.command[1] in query:
        target = await client.get_chat_id(message.command[1])
        for ids in target:
            try:
                info = await client.resolve_peer(ids)
                await client.invoke(raw.functions.messages.DeleteHistory(peer=info, max_id=0, revoke=True))
            except PeerIdInvalid:
                continue
            except (FloodWait, FloodPremiumWait) as e:
                await asyncio.sleep(e.value)
                info = await client.resolve_peer(ids)
                await client.invoke(raw.functions.messages.DeleteHistory(peer=info, max_id=0, revoke=True))
        return await proses.edit(
            langs("endchat_done").format(client.sukses, message.command[1]),
        )
    else:
        who = message.text.split()[1]
        try:
            info = await client.resolve_peer(who)
            await client.invoke(raw.functions.messages.DeleteHistory(peer=info, max_id=0, revoke=True))
        except PeerIdInvalid:
            pass
        return await proses.edit(langs("endchat_done").format(client.sukses, who))


async def create_cmd(client, message, langs):

    if len(message.command) < 3:
        return await message.edit_or_reply(
            langs("create_need_type").format(client.gagal, message.text.split()[0]),
        )
    group_type = message.command[1]
    split = message.command[2:]
    group_name = " ".join(split)
    proses = await animate_proses(message, client.proses, langs)
    args = ["gc", "ch"]
    if message.command[1] not in args:
        return await proses.edit(langs("create_need_type").format(client.gagal, message.text.split()[0]))
    try:
        desc = "Welcome To My " + ("Group" if group_type == "gc" else "Channel")
        created = "Group" if group_type == "gc" else "Channel"
        if group_type == "gc":
            _id = await client.create_supergroup(group_name, desc)
            link = await client.get_chat(_id.id)
            return await proses.edit(
                langs("create_success").format(client.sukses, created, group_name, link.invite_link),
                disable_web_page_preview=True,
            )
        elif group_type == "ch":
            _id = await client.create_channel(group_name, desc)
            link = await client.get_chat(_id.id)
            return await proses.edit(
                langs("create_success").format(client.sukses, created, group_name, link.invite_link),
                disable_web_page_preview=True,
            )
    except Exception as err:
        return await proses.edit(langs("error").format(client.gagal, str(err)))


async def getlink_cmd(client, message, langs):

    proses = await animate_proses(message, client.proses, langs)

    args = message.text.split()[1:]
    chat_id = message.chat.id
    member_limit = None

    if len(args) == 1:
        if args[0].isdigit():
            member_limit = int(args[0])
        else:
            chat_id = args[0]
    elif len(args) >= 2:
        chat_id = args[0]
        if args[1].isdigit():
            member_limit = int(args[1])

    try:
        if member_limit:
            link_data = await client.create_chat_invite_link(chat_id, member_limit=member_limit)
            link = link_data.invite_link
            teks = langs("getlink_success").format(client.sukses, chat_id, member_limit, link)
        else:
            link = await client.export_chat_invite_link(chat_id)
            teks = langs("getlink_success").format(client.sukses, chat_id, "Unlimited", link)

        return await proses.edit(teks, disable_web_page_preview=True)

    except Exception as er:
        return await proses.edit(langs("error").format(client.gagal, str(er)))


async def cekmember_cmd(client, message, langs):

    chat_id = message.command[1] if len(message.command) > 1 else message.chat.id

    proses = await animate_proses(message, client.proses, langs)
    try:
        member_count = await client.get_chat_members_count(chat_id)
        await asyncio.sleep(1)
        return await proses.edit(langs("chat_member_count").format(client.sukses, chat_id, member_count))
    except Exception as e:
        return await proses.edit(langs("error").format(client.gagal, str(e)))


async def cekonline_cmd(client, message, langs):

    chat_id = message.command[1] if len(message.command) > 1 else message.chat.id

    proses = await animate_proses(message, client.proses, langs)
    try:
        member_online = await client.get_chat_online_count(chat_id)
        await asyncio.sleep(1)
        return await proses.edit(langs("chat_online_count").format(client.sukses, member_online, chat_id))
    except Exception as e:
        return await proses.edit(langs("error").format(client.gagal, str(e)))


async def cekmsg_cmd(client, message, langs):

    chat_id = message.chat.id
    user_id = None

    if len(message.command) > 1:
        chat_id = message.command[1] if message.command[1].isdigit() else chat_id
        user_id = message.command[2] if len(message.command) > 2 else message.command[1]
    elif message.reply_to_message:
        user_id = message.reply_to_message.from_user.id

    if not user_id:
        return await message.edit_or_reply(
            langs("valid_user").format(client.gagal),
        )

    try:
        user = await client.get_users(user_id)
        umention = user.mention
    except (PeerIdInvalid, KeyError):
        return await message.edit_or_reply(langs("valid_user").format(client.gagal))
    proses = await animate_proses(message, client.proses, langs)

    try:

        total_msg = await client.search_messages_count(chat_id, from_user=user.id)
        await asyncio.sleep(1)
        return await proses.edit(langs("chat_msg_count").format(client.sukses, umention, chat_id, total_msg))
    except Exception as e:
        return await proses.edit(langs("error").format(client.gagal, str(e)))


async def invite_cmd(client, message, langs):

    proses = await animate_proses(message, client.proses, langs)
    users = message.text.split()[1:]
    if not users:
        await proses.edit(f"{client.gagal}<b>Please provide a list of users to invite.</b>")
        return
    chat_id = message.chat.id
    invite_error = langs("invite_error").format(client.gagal)
    sukses, gagal = 0, 0
    for user in users:
        try:
            await client.add_chat_members(chat_id, user)
            await proses.edit(f"{client.sukses}<b>Succesfully adding {user}</b>")
            sukses += 1
            await asyncio.sleep(1)
        except UserNotMutualContact:
            invite_error += langs("invite_not_mutual").format(user)
            gagal += 1
        except UserPrivacyRestricted:
            invite_error += langs("invite_private").format(user)
            gagal += 1
        except (FloodWait, FloodPremiumWait) as e:
            await asyncio.sleep(e.value)
            await client.add_chat_members(chat_id, user)
        except PeerFlood:
            invite_error += langs("invite_peerflood").format(user)
            gagal += 1
        except Exception as e:
            invite_error += langs("error").format(client.gagal, str(e))
            gagal += 1
    if gagal > 0:
        result = langs("invite_success").format(client.sukses, sukses, gagal, len(users)) + "\n" + invite_error
        return await proses.edit(result)
    result = langs("invite_success").format(client.sukses, sukses, gagal, len(users))
    return await proses.edit(result)


def random_emoji():
    emojis = "🍦 🎈 🎸 🌼 🌳 🚀 🎩 📷 💡 🏄‍♂️ 🎹 🚲 🍕 🌟 🎨 📚 🚁 🎮 🍔 🍉 🎉 🎵 🌸 🌈 🏝️ 🌞 🎢 🚗 🎭 🍩 🎲 📱 🏖️ 🛸 🧩 🚢 🎠 🏰 🎯 🥳 🎰 🛒 🧸 🛺 🧊 🛷 🦩 🎡 🎣 🏹 🧁 🥨 🎻 🎺 🥁 🛹".split(
        " "
    )
    return random.choice(emojis)


async def all_cmd(client, message, langs):

    replied = message.reply_to_message
    prefix = ubot_prefixes.get(client.me.id, DEFAULT_PREFIXES)
    if len(message.command) < 2 and not replied:
        return await message.reply(langs("reply_needed").format(client.gagal))
    task_id = ctx.task_manager.start_task(client.me.id)
    try:
        inline = await ButtonUtils.send_inline_bot_result(
            message,
            message.chat.id,
            ctx.bot.me.username,
            f"inline_cancel {task_id}",
        )
        if inline:
            await message.delete()
    except Exception:
        await message.reply(langs("running_tasks").format(client.proses, "mention", task_id, prefix[0]))
    proses_msg = langs("running_tasks").format(client.proses, "mention", task_id, prefix[0])
    chat_title = message.chat.title

    async def tag_members():
        if replied:
            usernum = 0
            usertxt = ""
            try:
                async for m in client.get_chat_members(message.chat.id):
                    if not ctx.task_manager.is_active(task_id, client.me.id):
                        break
                    if m.user.is_deleted or m.user.is_bot:
                        continue
                    usernum += 1
                    usertxt += f"[{random_emoji()}](tg://user?id={m.user.id}) "
                    if usernum == 7:
                        await replied.reply_text(
                            f"<b>{chat_title}</b>\n" f"<blockquote>{usertxt}</blockquote>\n\n" f"{proses_msg}",
                            disable_web_page_preview=True,
                        )
                        await asyncio.sleep(1)
                        usernum = 0
                        usertxt = ""
                if usernum != 0:
                    await replied.reply_text(
                        f"<b>{chat_title}</b>\n" f"<blockquote>{usertxt}</blockquote>\n\n" f"{proses_msg}",
                        disable_web_page_preview=True,
                    )
            except (FloodWait, FloodPremiumWait) as e:
                await asyncio.sleep(e.value)
            finally:
                ctx.task_manager.end_task(task_id, client.me.id)
        else:
            try:
                usernum = 0
                usertxt = ""
                text = message.text.split(maxsplit=1)[1]
                async for m in client.get_chat_members(message.chat.id):
                    if m.user.is_deleted or m.user.is_bot:
                        continue
                    if not ctx.task_manager.is_active(task_id, client.me.id):
                        break
                    usernum += 1
                    usertxt += f"[{random_emoji()}](tg://user?id={m.user.id}) "
                    if usernum == 7:
                        await client.send_message(
                            message.chat.id,
                            f"<b>{chat_title}</b>\n"
                            f"<blockquote><b>{text}</b>\n\n{usertxt}</blockquote>\n\n"
                            f"{proses_msg}",
                            disable_web_page_preview=True,
                        )
                        await asyncio.sleep(2)
                        usernum = 0
                        usertxt = ""
                if usernum != 0:
                    await client.send_message(
                        message.chat.id,
                        f"<b>{chat_title}</b>\n"
                        f"<blockquote><b>{text}</b>\n\n{usertxt}</blockquote>\n\n"
                        f"{proses_msg}",
                        disable_web_page_preview=True,
                    )
            except (FloodWait, FloodPremiumWait) as e:
                await asyncio.sleep(e.value)
            finally:
                ctx.task_manager.end_task(task_id, client.me.id)

    try:
        await asyncio.wait_for(tag_members(), timeout=300)  # 300 seconds = 5 minutes
    except TimeoutError:
        ctx.task_manager.end_task(task_id, client.me.id)
        await message.edit_or_reply(
            langs("tasks_timeout").format(client.gagal, task_id),
        )

    try:
        data_todelete = ctx.state.get(
            f"inline_cancel {task_id}",
            f"inline_cancel {task_id}",
        )
        chatid = int(data_todelete.get("chat"))
        msgid = int(data_todelete.get("_id"))
        await client.delete_messages(chatid, msgid)
    except Exception:
        pass


async def tagadmins_cmd(client, message, langs):

    proses = await animate_proses(message, client.proses, langs)
    replied = message.reply_to_message
    prefix = ubot_prefixes.get(client.me.id, DEFAULT_PREFIXES)
    if not replied and len(message.text.split()) == 1:
        return await proses.edit(langs("reply_needed").format(client.gagal))
    task_id = ctx.task_manager.start_task(client.me.id)
    await proses.edit(langs("running_tasks").format(client.proses, "mention admins", task_id, prefix[0]))
    if replied:
        usernum = 0
        usertxt = ""
        try:
            async for m in client.get_chat_members(message.chat.id, filter=ChatMembersFilter.ADMINISTRATORS):
                if not ctx.task_manager.is_active(task_id, client.me.id):
                    break
                if m.user.is_deleted or m.user.is_bot:
                    continue
                usernum += 1
                usertxt += f"[{random_emoji()}](tg://user?id={m.user.id})  "
                if usernum == 7:
                    await replied.reply_text(
                        usertxt,
                        disable_web_page_preview=True,
                    )
                    await asyncio.sleep(1)
                    usernum = 0
                    usertxt = ""
            if usernum != 0:
                await replied.reply_text(
                    usertxt,
                    disable_web_page_preview=True,
                )
        except (FloodWait, FloodPremiumWait) as e:
            await asyncio.sleep(e.value)
        finally:
            ctx.task_manager.end_task(task_id, client.me.id)
    else:
        usernum = 0
        usertxt = ""
        try:
            text = message.text.split(maxsplit=1)[1]
            async for m in client.get_chat_members(message.chat.id, filter=ChatMembersFilter.ADMINISTRATORS):
                if not ctx.task_manager.is_active(task_id, client.me.id):
                    break
                if m.user.is_deleted or m.user.is_bot:
                    continue
                usernum += 1
                usertxt += f"[{random_emoji()}](tg://user?id={m.user.id}) "
                if usernum == 7:
                    await client.send_message(
                        message.chat.id,
                        f"{text}\n{usertxt}",
                        disable_web_page_preview=True,
                    )
                    await asyncio.sleep(2)
                    usernum = 0
                    usertxt = ""
            if usernum != 0:
                await client.send_message(
                    message.chat.id,
                    f"<b>{text}</b>\n\n{usertxt}",
                    disable_web_page_preview=True,
                )
        except (FloodWait, FloodPremiumWait) as e:
            await asyncio.sleep(e.value)
        finally:
            ctx.task_manager.end_task(task_id, client.me.id)
    return await proses.delete()


async def inviteall_cmd(client, message, langs):

    proses = await animate_proses(message, client.proses, langs)
    if len(message.command) < 2:
        return await proses.edit(langs("valid_inviteall").format(client.gagal, message.text.split()[0]))
    source_chat_username = message.text.split()[1]
    try:
        source_chat = await client.get_chat(source_chat_username)
    except Exception as e:
        return await proses.edit(langs("error").format(client.gagal, str(e)))
    if source_chat.type not in (
        enums.ChatType.GROUP,
        enums.ChatType.SUPERGROUP,
        enums.ChatType.CHANNEL,
    ):
        return await proses.edit(langs("inviteall_invalid_source").format(client.gagal, source_chat_username))
    target_chat = message.chat
    await proses.edit(langs("inviteall_proses").format(client.proses, source_chat_username, target_chat.title))
    invited = 0
    skipped = 0
    total = await client.get_chat_members_count(source_chat.id)
    try:
        async for member in client.get_chat_members(source_chat.id):
            user = member.user

            if user.is_bot or user.is_deleted:
                skipped += 1
                continue

            try:
                await client.add_chat_members(target_chat.id, user.id)
                invited += 1
                await asyncio.sleep(2)

            except (UserAlreadyParticipant, UserPrivacyRestricted):
                skipped += 1

            except PeerFlood:
                await proses.edit(langs("invite_peerflood").format(client.gagal))
                break

            except (FloodWait, FloodPremiumWait) as e:
                await asyncio.sleep(e.value)
                await client.add_chat_members(target_chat.id, user.id)
                invited += 1
                await asyncio.sleep(2)

            except Exception:
                skipped += 1
                await asyncio.sleep(1)

        return await proses.edit(
            langs("inviteall_done").format(
                client.sukses, source_chat_username, target_chat.title, total, invited, skipped
            )
        )
    except Exception as e:
        return await proses.edit(langs("error").format(client.gagal, str(e)))


async def force_del_cmd(client, message, langs):
    data = await ctx.db.get_var(client.me.id, "FORCE_DEL") or []
    if not data:
        return
    user = message.from_user if message.from_user else message.sender_chat
    target = next((i for i in data if user.id == int(i["target"])), None)
    if target is None:
        return
    try:
        await client.delete_messages(message.chat.id, message.id)
    except Exception:
        pass


async def deleter_cmd(client, message, langs):

    if message.command[0] == "dmute":
        reply = message.reply_to_message
        try:
            target = reply.from_user.id if reply else message.text.split()[1]
        except (AttributeError, IndexError):
            return await message.edit_or_reply(langs("valid_user").format(client.gagal))
        try:
            user = await client.get_users(target)
        except (PeerIdInvalid, KeyError, UsernameInvalid, UsernameNotOccupied):
            return await message.edit_or_reply(langs("valid_user").format(client.gagal))
        mention = user.mention
        user_id = user.id
        title = message.chat.title
        if user_id == client.me.id or user_id in DEVS:
            return await message.edit_or_reply(langs("go_heal").format(client.gagal))
        data = await ctx.db.get_var(client.me.id, "FORCE_DEL") or []
        target = next((i for i in data if user_id == int(i["target"])), None)
        if target:
            return await message.delete()
        added = {
            "chat_id": message.chat.id,
            "title": title,
            "target": user_id,
            "mention": mention,
        }
        data.append(added)
        await ctx.db.set_var(client.me.id, "FORCE_DEL", data)
        return await message.edit_or_reply(langs("delmute_added").format(client.sukses, mention))
    elif message.command[0] == "undmute":
        data = await ctx.db.get_var(client.me.id, "FORCE_DEL") or []
        if len(message.command) < 2:
            return await message.edit_or_reply(langs("autobc_del_need_value").format(client.gagal))
        value = message.command[1]
        if value == "all":
            await ctx.db.set_var(client.me.id, "FORCE_DEL", [])
            return await message.edit_or_reply(langs("delmute_deleted_all").format(client.sukses))
        try:
            value = int(value)
        except Exception:
            return await message.edit_or_reply(langs("autobc_del_need_value").format(client.gagal))
        try:
            value = int(value) - 1
            data.pop(value)
            await ctx.db.set_var(client.me.id, "FORCE_DEL", data)
            return await message.edit_or_reply(langs("delmute_deleted").format(client.sukses, value + 1))
        except Exception as error:
            return await message.edit_or_reply(langs("error").format(client.gagal, str(error)))
    elif message.command[0] == "getdmute":
        data = await ctx.db.get_var(client.me.id, "FORCE_DEL") or []
        if not data:
            return await message.edit_or_reply(langs("delmute_empty").format(client.gagal))
        msg = langs("delmute_list").format(client.warn)
        for count, name in enumerate(data, 1):
            msg += f"**{count}. {name.get('title')} | {name.get('mention')}**\n"
        return await message.edit_or_reply(msg)


async def clean_up_member(client, message, langs):

    proses = await animate_proses(message, client.proses, langs)

    chat_id = message.chat.id
    removed_count = 0
    total_checked = 0

    try:
        async for member in client.get_chat_members(chat_id):
            user = member.user
            total_checked += 1

            if user.is_bot or member.status in [
                enums.ChatMemberStatus.ADMINISTRATOR,
                enums.ChatMemberStatus.OWNER,
            ]:
                continue

            try:
                count = await client.get_chat_history_count(user.id)
                if count == 0:
                    await client.ban_chat_member(chat_id, user.id)
                    await asyncio.sleep(1)
                    await client.unban_chat_member(chat_id, user.id)
                    removed_count += 1
                    await asyncio.sleep(0.5)

            except (PeerIdInvalid, UserDeactivated):
                await client.ban_chat_member(chat_id, user.id)
                await asyncio.sleep(1)
                await client.unban_chat_member(chat_id, user.id)
                removed_count += 1
                await asyncio.sleep(0.5)

            except FloodWait as e:
                await asyncio.sleep(e.value + 1)
                return await clean_up_member(client, message, langs)

            except Exception as er:
                print(f"Error saat cek {user.id}: {er}")
                continue

        return await proses.edit(
            f"{client.sukses} **Cleanup Selesai!**\n\n"
            f"👥 Total diperiksa: `{total_checked}`\n"
            f"🗑️ Dikeluarkan: `{removed_count}`"
        )

    except Exception as er:
        return await proses.edit(langs("error").format(client.gagal, str(er)))
