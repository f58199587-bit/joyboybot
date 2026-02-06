import asyncio
import os
import traceback
from uuid import uuid4

from pyrogram import types
from pyrogram.enums import ChatType, MessageMediaType
from pyrogram.errors import (
    ChannelInvalid,
    ChannelPrivate,
    ChatForwardsRestricted,
    ChatRestricted,
    ChatSendInlineForbidden,
    ChatSendPlainForbidden,
    ChatWriteForbidden,
    FileReferenceExpired,
    FloodPremiumWait,
    FloodWait,
    Forbidden,
    InputUserDeactivated,
    NotAcceptable,
    PeerFlood,
    PeerIdInvalid,
    PrivacyPremiumRequired,
    RpcCallFail,
    SlowmodeWait,
    TopicClosed,
    UserBannedInChannel,
    VoiceMessagesForbidden,
)

from src.config import BLACKLIST_GCAST, DEFAULT_PREFIXES, DEVS, ctx, ubot_prefixes
from src.helpers import ButtonUtils, Tools, animate_proses
from src.logs import logger


async def set_tread_topic(client, message, value, msg, langs):
    try:
        info_chat = await client.get_chat(value)
    except Exception as error:
        return await msg.edit(langs("error").format(client.gagal, str(error)))

    if info_chat.is_forum:
        try:
            uniq = str(uuid4())
            _data_inline = {
                "idm": id(message),
                "chat_id": info_chat.id,
                "client_id": client.me.id,
            }
            ctx.state.set(uniq.split("-")[0], "chose_topic", _data_inline)
            inline = await ButtonUtils.send_inline_bot_result(
                message,
                message.chat.id,
                ctx.bot.me.username,
                f"inline_settopic {uniq.split('-')[0]}",
            )
            if inline:
                return await msg.delete()
        except Exception as er:
            return await msg.edit(langs("error").format(client.gagal, str(er)))
    else:
        return await msg.edit(langs("chat_not_forum").format(client.gagal))


async def bc_cmd(client, message, langs):

    pong_, uptime_, owner_, ubot_, proses_, sukses_ = await client.get_costum_text()
    proses = await animate_proses(message, client.proses, langs)
    if not proses:
        return

    command, text = client.extract_type_and_msg(message)
    inline_deleted = False

    if command not in ["group", "private", "all", "db", "topic"] or not text:
        return await proses.edit(langs("valid_bc_command").format(client.gagal, message.text.split()[0]))
    if command == "topic":
        return await set_tread_topic(client, message, text, proses, langs)
    task_id = ctx.task_manager.start_task(client.me.id)
    prefix = ubot_prefixes.get(client.me.id, DEFAULT_PREFIXES)
    try:
        inline = await ButtonUtils.send_inline_bot_result(
            message,
            message.chat.id,
            ctx.bot.me.username,
            f"inline_cancel {task_id}",
        )
        if inline:
            await proses.delete()
            inline_deleted = True
    except Exception:
        await proses.edit(langs("running_tasks").format(client.proses, command, task_id, prefix[0]))
    chats = await client.get_chat_id(command)
    blacklist = await ctx.db.get_list_from_var(client.me.id, "BLACKLIST_GCAST")
    done, failed = 0, 0
    error = langs("error_bc").format(client.gagal, command)
    try:
        if command == "db":
            return await broadcast_db(
                client,
                message,
                prefix,
                done,
                failed,
                blacklist,
                ctx.task_manager,
                task_id,
                proses,
                inline_deleted,
                langs,
            )
        msg_text = text.text or text.caption or "" if message.reply_to_message else text
        _, inline_button = ButtonUtils.parse_msg_buttons(msg_text)
        if inline_button:
            return await broadcast_with_buttons(
                client,
                message,
                task_id,
                proses,
                inline_deleted,
                chats,
                text,
                done,
                failed,
                error,
                command,
                owner_,
                prefix,
                blacklist,
                langs,
            )
        for chat_id in chats:
            if not ctx.task_manager.is_active(task_id, client.me.id):
                break
            db_key = f"topic_{client.me.id}_{chat_id}"
            data_thread_id = await ctx.db.get_var(client.me.id, db_key)
            thread_id = int(data_thread_id["topic_id"]) if data_thread_id else None

            if chat_id in blacklist or chat_id in BLACKLIST_GCAST or chat_id in DEVS:
                continue
            try:
                formated_text = await Tools.escape_filter(message, msg_text, Tools.parse_words, target_chat_id=chat_id)
            except Exception:
                formated_text = msg_text
            try:
                await (
                    text.copy(chat_id, message_thread_id=thread_id)
                    if message.reply_to_message
                    else client.send_message(chat_id, formated_text, message_thread_id=thread_id)
                )
                done += 1
                await asyncio.sleep(0.2)
            except ChatForwardsRestricted:
                break
            except ChannelPrivate:
                continue
            except PrivacyPremiumRequired:
                continue
            except FileReferenceExpired:
                continue

            except ChatRestricted:
                error += langs("chat_restricted").format(client.gagal, chat_id)
                failed += 1
                continue

            except RpcCallFail:
                continue
            except TopicClosed:
                continue

            except SlowmodeWait as e:
                error += langs("chat_slowmode").format(client.gagal, str(e.value), chat_id)
                failed += 1
                continue

            except ChatWriteForbidden:
                error += langs("chat_forbidden").format(client.gagal, chat_id)
                failed += 1
                continue

            except Forbidden:
                error += langs("chat_forbidden").format(client.gagal, chat_id)
                failed += 1
                continue

            except ChatSendPlainForbidden:
                error += langs("chat_send_plain").format(client.gagal, chat_id)
                failed += 1
                continue

            except UserBannedInChannel:
                error += langs("user_banned_channel").format(client.gagal, chat_id)
                failed += 1
                continue

            except PeerIdInvalid:
                continue

            except InputUserDeactivated:
                continue

            except NotAcceptable:
                error += langs("chat_acceptable").format(client.gagal, chat_id)
                continue

            except VoiceMessagesForbidden:
                continue

            except (FloodWait, FloodPremiumWait) as e:
                await asyncio.sleep(e.value)
                try:
                    await (
                        text.copy(chat_id, message_thread_id=thread_id)
                        if message.reply_to_message
                        else client.send_message(chat_id, formated_text, message_thread_id=thread_id)
                    )
                    done += 1
                    await asyncio.sleep(0.2)
                except Exception:
                    continue

    finally:
        ctx.task_manager.end_task(task_id, client.me.id)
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
    result_message = message.edit_or_reply if inline_deleted else proses.edit
    error_dir = ".cache/"
    if not os.path.exists(error_dir):
        os.makedirs(error_dir, exist_ok=True)
    with open(f"{error_dir}/{client.me.id}_errors.txt", "w") as error_file:
        error_file.write(error)
    if len(error) > 50:
        return await result_message(
            langs("broadcast_sent_error").format(
                client.warn,
                client.sukses,
                done,
                client.gagal,
                failed,
                client.msg,
                command,
                client.robot,
                task_id,
                client.profil,
                owner_,
                prefix[0],
            ),
        )
    return await result_message(
        langs("broadcast_sent").format(
            client.warn,
            client.sukses,
            done,
            client.gagal,
            failed,
            client.msg,
            command,
            client.robot,
            task_id,
            client.profil,
            owner_,
        ),
    )


async def gcast_cmd(client, message, langs):

    pong_, uptime_, owner_, ubot_, proses_, sukses_ = await client.get_costum_text()
    proses = await animate_proses(message, client.proses, langs)
    if not proses:
        return

    text = client.get_message(message)

    if not text:
        return await proses.edit(langs("autobc_need_text").format(client.gagal))
    task_id = ctx.task_manager.start_task(client.me.id)
    prefix = ubot_prefixes.get(client.me.id, DEFAULT_PREFIXES)
    inline_deleted = False
    try:
        inline = await ButtonUtils.send_inline_bot_result(
            message,
            message.chat.id,
            ctx.bot.me.username,
            f"inline_cancel {task_id}",
        )
        if inline:
            await proses.delete()
            inline_deleted = True

    except Exception:
        await proses.edit(langs("running_tasks").format(client.proses, "gcast", task_id, prefix[0]))
    chats = await client.get_chat_id("group")
    blacklist = await ctx.db.get_list_from_var(client.me.id, "BLACKLIST_GCAST")
    done, failed = 0, 0
    error = langs("error_bc").format(client.gagal, "gcast")
    msg_text = text.text or text.caption or "" if message.reply_to_message else text
    _, inline_button = ButtonUtils.parse_msg_buttons(msg_text)
    if inline_button:
        return await broadcast_with_buttons(
            client,
            message,
            task_id,
            proses,
            inline_deleted,
            chats,
            text,
            done,
            failed,
            error,
            "group",
            owner_,
            prefix,
            blacklist,
            langs,
        )
    try:

        for chat_id in chats:
            if not ctx.task_manager.is_active(task_id, client.me.id):
                break
            db_key = f"topic_{client.me.id}_{chat_id}"
            data_thread_id = await ctx.db.get_var(client.me.id, db_key)
            thread_id = int(data_thread_id["topic_id"]) if data_thread_id else None
            if chat_id in blacklist or chat_id in BLACKLIST_GCAST or chat_id in DEVS:
                continue
            try:
                formated_text = await Tools.escape_filter(message, msg_text, Tools.parse_words, target_chat_id=chat_id)
            except Exception:
                formated_text = msg_text
            try:
                await (
                    text.copy(chat_id, message_thread_id=thread_id)
                    if message.reply_to_message
                    else client.send_message(chat_id, formated_text, message_thread_id=thread_id)
                )
                done += 1
                await asyncio.sleep(0.2)
            except ChatForwardsRestricted:
                break
            except ChannelPrivate:
                continue
            except FileReferenceExpired:
                continue

            except ChatRestricted:
                error += langs("chat_restricted").format(client.gagal, chat_id)
                failed += 1
                continue

            except RpcCallFail:
                continue

            except TopicClosed:
                continue

            except SlowmodeWait as e:
                error += langs("chat_slowmode").format(client.gagal, e.value, chat_id)
                failed += 1
                continue

            except ChatWriteForbidden:
                error += langs("chat_forbidden").format(client.gagal, chat_id)
                failed += 1
                continue

            except Forbidden:
                error += langs("chat_forbidden").format(client.gagal, chat_id)
                failed += 1
                continue

            except ChatSendPlainForbidden:
                error += langs("chat_send_plain").format(client.gagal, chat_id)
                failed += 1
                continue

            except UserBannedInChannel:
                error += langs("user_banned_channel").format(client.gagal, chat_id)
                failed += 1
                continue

            except PeerIdInvalid:
                continue
            except NotAcceptable:
                error += langs("chat_acceptable").format(client.gagal, chat_id)
                continue

            except (FloodWait, FloodPremiumWait) as e:
                await asyncio.sleep(e.value)
                try:
                    await (
                        text.copy(chat_id, message_thread_id=thread_id)
                        if message.reply_to_message
                        else client.send_message(chat_id, formated_text, message_thread_id=thread_id)
                    )
                    done += 1
                    await asyncio.sleep(0.2)
                except Exception:
                    continue

    finally:
        ctx.task_manager.end_task(task_id, client.me.id)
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
    result_message = message.edit_or_reply if inline_deleted else proses.edit
    error_dir = ".cache/"
    if not os.path.exists(error_dir):
        os.makedirs(error_dir, exist_ok=True)
    with open(f"{error_dir}/{client.me.id}_errors.txt", "w") as error_file:
        error_file.write(error)
    if len(error) > 50:
        return await result_message(
            langs("broadcast_sent_error").format(
                client.warn,
                client.sukses,
                done,
                client.gagal,
                failed,
                client.msg,
                "gcast",
                client.robot,
                task_id,
                client.profil,
                owner_,
                prefix[0],
            ),
        )
    return await result_message(
        langs("broadcast_sent").format(
            client.warn,
            client.sukses,
            done,
            client.gagal,
            failed,
            client.msg,
            "gcast",
            client.robot,
            task_id,
            client.profil,
            owner_,
        ),
    )


async def ucast_cmd(client, message, langs):

    pong_, uptime_, owner_, ubot_, proses_, sukses_ = await client.get_costum_text()
    proses = await animate_proses(message, client.proses, langs)
    if not proses:
        return

    text = client.get_message(message)

    if not text:
        return await proses.edit(langs("autobc_need_text").format(client.gagal))
    task_id = ctx.task_manager.start_task(client.me.id)
    prefix = ubot_prefixes.get(client.me.id, DEFAULT_PREFIXES)
    inline_deleted = False
    try:
        inline = await ButtonUtils.send_inline_bot_result(
            message,
            message.chat.id,
            ctx.bot.me.username,
            f"inline_cancel {task_id}",
        )
        if inline:
            await proses.delete()
            inline_deleted = True
    except Exception:
        await proses.edit(langs("running_tasks").format(client.proses, "ucast", task_id, prefix[0]))
    chats = await client.get_chat_id("private")
    blacklist = await ctx.db.get_list_from_var(client.me.id, "BLACKLIST_GCAST")
    done, failed = 0, 0
    error = langs("error_bc").format(client.gagal, "ucast")
    msg_text = text.text or text.caption or "" if message.reply_to_message else text
    _, inline_button = ButtonUtils.parse_msg_buttons(msg_text)
    if inline_button:
        return await broadcast_with_buttons(
            client,
            message,
            task_id,
            proses,
            inline_deleted,
            chats,
            text,
            done,
            failed,
            error,
            "private",
            owner_,
            prefix,
            blacklist,
            langs,
        )
    try:
        for chat_id in chats:
            if not ctx.task_manager.is_active(task_id, client.me.id):
                break
            if chat_id in blacklist or chat_id in BLACKLIST_GCAST or chat_id in DEVS:
                continue
            try:
                formated_text = await Tools.escape_filter(message, msg_text, Tools.parse_words, target_chat_id=chat_id)
            except Exception:
                formated_text = msg_text
            try:
                await (text.copy(chat_id) if message.reply_to_message else client.send_message(chat_id, formated_text))
                done += 1
                await asyncio.sleep(0.2)
            except ChatForwardsRestricted:
                break
            except PeerFlood:
                continue

            except ChatRestricted:
                error += langs("chat_restricted").format(client.gagal, chat_id)
                failed += 1
                continue

            except RpcCallFail:
                continue
            except FileReferenceExpired:
                continue

            except InputUserDeactivated:
                continue

            except PrivacyPremiumRequired:
                continue

            except VoiceMessagesForbidden:
                continue

            except UserBannedInChannel:
                error += langs("user_banned_in_channel").format(client.gagal, chat_id)
                failed += 1
                continue

            except PeerIdInvalid:
                continue

            except (FloodWait, FloodPremiumWait) as e:
                await asyncio.sleep(e.value)
                try:
                    await (
                        text.copy(chat_id) if message.reply_to_message else client.send_message(chat_id, formated_text)
                    )
                    done += 1
                    await asyncio.sleep(0.2)
                except Exception:
                    continue

    finally:
        ctx.task_manager.end_task(task_id, client.me.id)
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
    result_message = message.edit_or_reply if inline_deleted else proses.edit
    error_dir = ".cache/"
    if not os.path.exists(error_dir):
        os.makedirs(error_dir, exist_ok=True)
    with open(f"{error_dir}/{client.me.id}_errors.txt", "w") as error_file:
        error_file.write(error)
    if len(error) > 50:
        return await result_message(
            langs("broadcast_sent_error").format(
                client.warn,
                client.sukses,
                done,
                client.gagal,
                failed,
                client.msg,
                "ucast",
                client.robot,
                task_id,
                client.profil,
                owner_,
                prefix[0],
            ),
        )
    return await result_message(
        langs("broadcast_sent").format(
            client.warn,
            client.sukses,
            done,
            client.gagal,
            failed,
            client.msg,
            "ucast",
            client.robot,
            task_id,
            client.profil,
            owner_,
        ),
    )


async def bcerror_cmd(client, message, langs):
    oy = await message.edit_or_reply(langs("proses_msg").format(client.proses))
    try:
        error_file = f".cache/{client.me.id}_errors.txt"
        try:
            with open(error_file, "r") as f:
                content = f.read().strip()

            if not content:
                await oy.edit(langs("no_errors_found").format(client.sukses))
                return
            if len(content) > 4096:
                try:
                    await message.reply_document(document=error_file, caption="Broadcast error log.")
                    return await oy.delete()
                except Exception:
                    await client.send_document("me", document=error_file, caption="Broadcast error log.")
                    return await oy.delete()

            return await oy.edit(langs("broadcast_log").format(client.sukses, content))
        except FileNotFoundError:
            return await oy.edit(langs("no_errors_found").format(client.sukses))

    except Exception as er:
        return await oy.edit(langs("error").format(client.gagal, str(er)))


async def broadcast_db(
    client,
    message,
    prefix,
    done,
    failed,
    blacklist,
    task,
    task_id,
    proses,
    inline_deleted,
    langs,
):
    command, text = client.extract_type_and_msg(message)
    pong_, uptime_, owner_, ubot_, proses_, sukses_ = await client.get_costum_text()
    chatsdb = await ctx.db.get_list_from_var(client.me.id, "BROADCASTDB")
    error = langs("error_bc").format(client.gagal, "db")
    if not chatsdb:
        return await proses.edit(langs("broadcast_no_db").format(client.gagal, prefix[0]))
    msg_text = text.text or text.caption or "" if message.reply_to_message else text
    _, inline_button = ButtonUtils.parse_msg_buttons(msg_text)
    if inline_button:
        return await broadcast_with_buttons(
            client,
            message,
            task_id,
            proses,
            inline_deleted,
            chatsdb,
            text,
            done,
            failed,
            error,
            command,
            owner_,
            prefix,
            blacklist,
            langs,
        )
    try:
        for chat_id in chatsdb:
            if not task.is_active(task_id, client.me.id):
                break
            if chat_id in blacklist or chat_id in BLACKLIST_GCAST or chat_id in DEVS:
                continue
            db_key = f"topic_{client.me.id}_{chat_id}"
            data_thread_id = await ctx.db.get_var(client.me.id, db_key)
            thread_id = int(data_thread_id["topic_id"]) if data_thread_id else None
            try:
                await (
                    text.copy(chat_id, message_thread_id=thread_id)
                    if message.reply_to_message
                    else client.send_message(chat_id, text, message_thread_id=thread_id)
                )
                done += 1
                await asyncio.sleep(0.2)
            except PrivacyPremiumRequired:
                continue

            except ChatRestricted:
                error += langs("chat_restricted").format(client.gagal, chat_id)
                failed += 1
                continue

            except RpcCallFail:
                continue
            except TopicClosed:
                continue
            except (FloodWait, FloodPremiumWait) as e:
                await asyncio.sleep(e.value)
                try:
                    await (
                        text.copy(chat_id, message_thread_id=thread_id)
                        if message.reply_to_message
                        else client.send_message(chat_id, text, message_thread_id=thread_id)
                    )
                    done += 1
                    await asyncio.sleep(0.2)
                except Exception:
                    continue
            except Exception:
                failed += 1
                continue
    finally:
        ctx.task_manager.end_task(task_id, client.me.id)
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
    result_message = message.edit_or_reply if inline_deleted else proses.edit
    return await result_message(
        langs("broadcast_sent").format(
            client.warn,
            client.sukses,
            done,
            client.gagal,
            failed,
            client.msg,
            command,
            client.robot,
            task_id,
            client.profil,
            owner_,
        ),
    )


async def cancel_cmd(client, message, langs):

    prefix = ubot_prefixes.get(client.me.id, DEFAULT_PREFIXES)
    if len(message.command) != 2:
        return await message.edit_or_reply(
            langs("provide_cancel_tasks").format(client.gagal, prefix[0]),
        )

    task_id = message.command[1]

    if not ctx.task_manager.is_active(task_id, client.me.id):
        return await message.edit_or_reply(
            langs("no_active_tasks").format(client.gagal, task_id),
        )
    ctx.task_manager.end_task(task_id, client.me.id)
    return await message.edit_or_reply(langs("ended_task").format(client.sukses, task_id))


async def addbl_cmd(client, message, langs):

    pp = await animate_proses(message, client.proses, langs)
    target = message.command[1] if len(message.command) > 1 else message.chat.id
    blacklist = await ctx.db.get_list_from_var(client.me.id, "BLACKLIST_GCAST")
    name = None
    try:
        chat = await client.get_chat(target)
        if isinstance(chat, types.ChatPreview):
            chat = await client.join_chat(target)
    except Exception as e:
        return await pp.edit(langs("error").format(client.gagal, str(e)))
    chat_type = chat.type
    chat_id = chat.id
    if chat_type in [ChatType.GROUP, ChatType.SUPERGROUP]:
        name = chat.title or langs("group")
    elif chat_type == ChatType.PRIVATE:
        name = f"{chat.first_name} {chat.last_name or ''}"
    if chat_id in blacklist:
        return await pp.edit(langs("is_addbl").format(client.gagal, name))
    await ctx.db.add_to_var(client.me.id, "BLACKLIST_GCAST", chat_id)
    return await pp.edit(langs("addbl_success").format(client.sukses, name))


async def delbl_cmd(client, message, langs):

    pp = await animate_proses(message, client.proses, langs)
    blacklist = await ctx.db.get_list_from_var(client.me.id, "BLACKLIST_GCAST")
    target = message.command[1] if len(message.command) > 1 else message.chat.id
    name = None
    if target == "all":
        for A in blacklist:
            await ctx.db.remove_from_var(client.me.id, "BLACKLIST_GCAST", A)
        return await pp.edit(langs("delbl_all").format(client.sukses, "blacklist"))
    try:
        chat = await client.get_chat(target)
        if isinstance(chat, types.ChatPreview):
            chat = await client.join_chat(target)
    except Exception as e:
        return await pp.edit(langs("error").format(client.gagal, str(e)))
    chat_type = chat.type
    chat_id = chat.id
    if chat_type in [ChatType.GROUP, ChatType.SUPERGROUP]:
        name = chat.title or langs("group")
    elif chat_type == ChatType.PRIVATE:
        name = f"{chat.first_name} {chat.last_name or ''}"
    if chat_id not in blacklist:
        return await pp.edit(langs("is_not_addbl").format(client.gagal, name))
    await ctx.db.remove_from_var(client.me.id, "BLACKLIST_GCAST", chat_id)
    return await pp.edit(langs("removebl_success").format(client.sukses, name))


async def listbl_cmd(client, message, langs):
    try:
        blacklist = await ctx.db.get_list_from_var(client.me.id, "BLACKLIST_GCAST")
        if len(blacklist) == 0:
            return await message.edit_or_reply(
                langs("bl_empty").format(client.gagal),
            )
        msg = langs("bl_list").format(client.msg, len(blacklist))
        for count, chat_id in enumerate(blacklist, 1):
            try:
                chat_info = await client.get_chat(chat_id)
            except (ChannelInvalid, AttributeError):
                await ctx.db.remove_from_var(client.me.id, "BLACKLIST_GCAST", chat_id)
                continue
            except Exception:
                msg += f"{count}. `{chat_id}`\n"
            if getattr(chat_info, "title"):
                name = chat_info.title
            else:
                name = f"{chat_info.first_name} {chat_info.last_name or ''}"
            msg += f"{count}. {name}|`{chat_info.id}`\n"
        text = f"<blockquote expandable>{msg}</blockquote>"
        return await message.edit_or_reply(text)
    except Exception as e:
        logger.error(f"Blacklist-Gcast List Error: {traceback.format_exc()}")
        return await message.edit_or_reply(langs("error").format(client.gagal, str(e)))


async def addbcdb_cmd(client, message, langs):
    pp = await animate_proses(message, client.proses, langs)
    target = message.command[1] if len(message.command) > 1 else message.chat.id
    bcdb = await ctx.db.get_list_from_var(client.me.id, "BROADCASTDB")
    try:
        chat = await client.get_chat(target)
        if isinstance(chat, types.ChatPreview):
            chat = await client.join_chat(target)
    except Exception as e:
        return await pp.edit(langs("error").format(client.gagal, str(e)))
    chat_type = chat.type
    chat_id = chat.id
    if chat_type in [ChatType.GROUP, ChatType.SUPERGROUP]:
        name = chat.title or langs("group")
    elif chat_type == ChatType.PRIVATE:
        name = f"{chat.first_name} {chat.last_name or ''}"
    if chat_id in bcdb:
        return await pp.edit(langs("is_bcdb").format(client.gagal, name))
    await ctx.db.add_to_var(client.me.id, "BROADCASTDB", chat_id)
    return await pp.edit(langs("add_bcdb").format(client.sukses, name))


async def delbcdb_cmd(client, message, langs):
    pp = await animate_proses(message, client.proses, langs)
    bcdb = await ctx.db.get_list_from_var(client.me.id, "BROADCASTDB")
    target = message.command[1] if len(message.command) > 1 else message.chat.id
    name = None
    if target == "all":
        for A in bcdb:
            await ctx.db.remove_from_var(client.me.id, "BROADCASTDB", A)
        return await pp.edit(langs("delbl_all").format(client.sukses, "broadcastdb"))
    try:
        chat = await client.get_chat(target)
        if isinstance(chat, types.ChatPreview):
            chat = await client.join_chat(target)
    except Exception as e:
        return await pp.edit(langs("error").format(client.gagal, str(e)))
    chat_type = chat.type
    chat_id = chat.id
    if chat_type in [ChatType.GROUP, ChatType.SUPERGROUP]:
        name = chat.title or langs("group")
    elif chat_type == ChatType.PRIVATE:
        name = f"{chat.first_name} {chat.last_name or ''}"
    if chat_id not in bcdb:
        return await pp.edit(langs("not_bcdb").format(client.gagal, name))
    await ctx.db.remove_from_var(client.me.id, "BROADCASTDB", chat_id)
    return await pp.edit(langs("remove_bcdb").format(client.sukses, name))


async def listbcdb_cmd(client, message, langs):
    try:
        blacklist = await ctx.db.get_list_from_var(client.me.id, "BROADCASTDB")
        if len(blacklist) == 0:
            return await message.edit_or_reply(
                langs("bcdb_empty").format(client.gagal),
            )
        msg = langs("bcdb_list").format(client.msg, len(blacklist))
        for count, chat_id in enumerate(blacklist, 1):
            try:
                chat_info = await client.get_chat(chat_id)
            except (ChannelInvalid, AttributeError):
                await ctx.db.remove_from_var(client.me.id, "BROADCASTDB", chat_id)
                continue
            except Exception:
                msg += f"{count}. `{chat_id}`\n"
            if getattr(chat_info, "title"):
                name = chat_info.title
            else:
                name = f"{chat_info.first_name} {chat_info.last_name or ''}"
            msg += f"{count}. {name}|`{chat_info.id}`\n"
        text = f"<blockquote expandable>{msg}</blockquote>"
        return await message.edit_or_reply(text)
    except Exception as e:
        logger.error(f"Broadcastdb List Error: {traceback.format_exc()}")
        return await message.edit_or_reply(langs("error").format(client.gagal, str(e)))


async def sendinline_cmd(client, message, langs):

    if message.reply_to_message:
        chat_id = message.chat.id if len(message.command) < 2 else message.text.split()[1]
        try:
            if message.reply_to_message.reply_markup:
                ctx.state.set(client.me.id, "inline_send", id(message))
                query = f"inline_send {client.me.id}"
                inline = await ButtonUtils.send_inline_bot_result(
                    message,
                    chat_id,
                    ctx.bot.me.username,
                    query,
                )
                if inline:
                    return await message.delete()
        except Exception as er:
            return await message.edit_or_reply(langs("error").format(client.gagal, str(er)))
        else:
            try:
                await message.reply_to_message.copy(chat_id)
                await message.delete()
                return
            except Exception as er:
                return await message.edit_or_reply(langs("error").format(client.gagal, str(er)))
    else:
        if len(message.command) < 3:
            return
        chat_id, chat_text = message.text.split(None, 2)[1:]
        try:
            if "/" in chat_id:
                to_chat, msg_id = chat_id.split("/")
                await client.send_message(to_chat, chat_text, reply_to_message_id=int(msg_id))
                await message.delete()
                return
            else:
                await client.send_message(chat_id, chat_text)
                await message.delete()
                return
        except Exception as er:
            return await message.edit_or_reply(langs("error").format(client.gagal, str(er)))


async def spam_cmd(client, message, langs):

    command = message.command[0]
    reply = message.reply_to_message
    task_id = ctx.task_manager.start_task(client.me.id)
    prefix = ubot_prefixes.get(client.me.id, DEFAULT_PREFIXES)
    try:
        if len(message.command) < 2:
            return await message.edit_or_reply(
                langs("valid_spam_command").format(
                    client.gagal, prefix[0], command, "[delay] " if command == "dspam" else ""
                ),
            )
        jumlah = int(message.command[1])
        count_delay = int(message.command[2]) if command == "dspam" and len(message.command) > 2 else 0
    except Exception as error:
        return await message.edit_or_reply(langs("error").format(client.gagal, str(error)))
    proses = await client.send_message(
        "me",
        langs("running_tasks").format(client.proses, command, task_id, prefix[0]),
    )
    await message.delete()
    if reply:
        text = reply.text
    else:
        if len(message.command) < (3 if command == "dspam" else 2):
            return await proses.edit(
                langs("valid_spam_command").format(
                    client.gagal, prefix[0], command, "[delay] " if command == "dspam" else ""
                )
            )
        text = message.text.split(None, 3 if command == "dspam" else 2)[-1]
    try:
        for i in range(jumlah):
            if not ctx.task_manager.is_active(task_id, client.me.id):
                break
            while True:
                try:
                    await (reply.copy(message.chat.id) if reply else message.reply(text))
                    break
                except (FloodWait, SlowmodeWait) as e:
                    await asyncio.sleep(e.value)
                    await (reply.copy(message.chat.id) if reply else message.reply(text))
                    break
                except Exception as error:
                    return await proses.edit(str(error))
            await asyncio.sleep(count_delay if command == "dspam" else 0.3)
    finally:
        ctx.task_manager.end_task(task_id, client.me.id)
    return await proses.delete()


async def broadcast_with_buttons(
    client,
    message,
    task_id,
    proses,
    inline_deleted,
    chats,
    original_msg,
    done,
    failed,
    error,
    command,
    owner_,
    prefix,
    blacklist,
    langs,
):
    msg_text = original_msg.text or original_msg.caption if message.reply_to_message else original_msg
    _text, inline_button = ButtonUtils.parse_msg_buttons(msg_text)
    uniq = str(uuid4())
    buttons = await ButtonUtils.create_inline_keyboard(inline_button, client.me.id)
    if original_msg.media and original_msg.media != MessageMediaType.WEB_PAGE_PREVIEW:
        copy = await original_msg.copy(ctx.bot.me.username)
        sent = await client.send_message(ctx.bot.me.username, "/id inline_broadcast", reply_to_message_id=copy.id)
        await asyncio.sleep(1)
        await sent.delete()
        await copy.delete()
        data_msg = ctx.state.get(client.me.id, "inline_broadcast")
        file_id = str(data_msg["file_id"])
        type = str(data_msg["type"])

    else:
        file_id = ""
        type = "text"
    try:
        for chat_id in chats:
            if not ctx.task_manager.is_active(task_id, client.me.id):
                break
            if chat_id in blacklist or chat_id in BLACKLIST_GCAST or chat_id in DEVS:
                continue
            db_key = f"topic_{client.me.id}_{chat_id}"
            data_thread_id = await ctx.db.get_var(client.me.id, db_key)
            thread_id = int(data_thread_id["topic_id"]) if data_thread_id else None
            formated_text = await Tools.escape_filter(message, _text, Tools.parse_words, target_chat_id=chat_id)
            _data_inline = {
                "text": formated_text,
                "idm": id(message),
                "buttons": buttons,
                "file_id": file_id,
                "type": type,
            }

            ctx.state.set(uniq.split("-")[0], "inline_broadcast", _data_inline)
            try:
                await ButtonUtils.send_inline_bot_result(
                    message,
                    chat_id,
                    ctx.bot.me.username,
                    f"inline_broadcast {uniq.split('-')[0]}",
                    message_thread_id=thread_id,
                )
                done += 1
                await asyncio.sleep(0.2)
            except ChatSendInlineForbidden:
                error += langs("chat_inline_disabled").format(client.gagal, chat_id)
                failed += 1
                continue
            except ChannelPrivate:
                continue
            except ChatRestricted:
                error += langs("chat_restricted").format(client.gagal, chat_id)
                failed += 1
                continue

            except RpcCallFail:
                continue

            except TopicClosed:
                continue

            except PrivacyPremiumRequired:
                continue

            except SlowmodeWait as e:
                error += langs("chat_slowmode").format(client.gagal, e.value, chat_id)
                failed += 1
                continue

            except ChatWriteForbidden:
                error += langs("chat_forbidden").format(client.gagal, chat_id)
                failed += 1
                continue

            except Forbidden:
                error += langs("chat_forbidden").format(client.gagal, chat_id)
                failed += 1
                continue

            except ChatSendPlainForbidden:
                error += langs("chat_send_plain").format(client.gagal, chat_id)
                failed += 1
                continue

            except UserBannedInChannel:
                error += langs("user_banned_channel").format(client.gagal, chat_id)
                failed += 1
                continue

            except PeerIdInvalid:
                continue

            except NotAcceptable:
                error += langs("chat_acceptable").format(client.gagal, chat_id)
                continue

            except (FloodWait, FloodPremiumWait) as e:
                await asyncio.sleep(e.value)
                try:
                    await ButtonUtils.send_inline_bot_result(
                        message,
                        chat_id,
                        ctx.bot.me.username,
                        f"inline_broadcast {uniq.split('-')[0]}",
                        message_thread_id=thread_id,
                    )
                    done += 1
                    await asyncio.sleep(0.2)
                except Exception:
                    continue
    finally:
        ctx.task_manager.end_task(task_id, client.me.id)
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
    result_message = message.edit_or_reply if inline_deleted else proses.edit
    error_dir = ".cache/"
    if not os.path.exists(error_dir):
        os.makedirs(error_dir, exist_ok=True)
    with open(f"{error_dir}/{client.me.id}_errors.txt", "w") as error_file:
        error_file.write(error)
    if len(error) > 50:
        return await result_message(
            langs("broadcast_sent_error").format(
                client.warn,
                client.sukses,
                done,
                client.gagal,
                failed,
                client.msg,
                command,
                client.robot,
                task_id,
                client.profil,
                owner_,
                prefix[0],
            ),
        )
    return await result_message(
        langs("broadcast_sent").format(
            client.warn,
            client.sukses,
            done,
            client.gagal,
            failed,
            client.msg,
            command,
            client.robot,
            task_id,
            client.profil,
            owner_,
        ),
    )
