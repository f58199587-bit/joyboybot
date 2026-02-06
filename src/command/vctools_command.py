import asyncio
import random
from uuid import uuid4

from pyrogram import types
from pyrogram.errors import ChannelInvalid, ChannelPrivate, ChatIdInvalid, PeerIdInvalid
from pyrogram.helpers import ikb
from pyrogram.raw import functions
from pyrogram.raw.functions.phone import DiscardGroupCall
from pyrogram.raw.types import InputGroupCall

from src.config import ctx
from src.helpers import animate_proses


def parse_chat_ids(raw_text):
    chat_ids = [x.strip().replace("https://t.me/", "") for x in raw_text.split(",") if x.strip()]
    return chat_ids


async def startvc_cmd(client, message, langs):

    args = message.command[1:]

    chat_id = None
    title = None

    if len(args) == 0:
        chat_id = message.chat.id
    elif len(args) == 1:
        if args[0].startswith("@"):
            try:
                chat_id = (await client.get_chat(args[0])).id
            except Exception as err:
                return await message.edit_or_reply(langs("error").format(client.gagal, str(err)))
        elif args[0].startswith("-100"):
            chat_id = int(args[0])
        else:
            chat_id = message.chat.id
            title = args[0]
    elif len(args) == 2:
        if args[0].startswith("@"):
            chat_id = (await client.get_chat(args[0])).id
            title = args[1]
        elif args[0].startswith("-100"):
            chat_id = int(args[0])
            title = args[1]
        else:
            try:
                chat_id = int(args[0])
            except Exception as err:
                return await message.edit_or_reply(langs("error").format(client.gagal, str(err)))
            title = args[1]
    elif len(args) == 2 and not args[0].startswith("@") and not args[0].startswith("-100"):
        chat_id = message.chat.id
        title = args[0]

    if chat_id is None:
        chat_id = message.chat.id

    pros = await animate_proses(message, client.proses, langs)

    try:
        chat = await client.get_chat(chat_id)
        chat_title = chat.title
        if title is None:
            title = chat.title
    except Exception:
        chat_title = chat_id
        if title is None:
            title = chat_id

    group_call = await client.get_call(chat_id)
    if group_call:
        title = group_call.title if group_call.title else chat_title
        return await pros.edit(
            langs("group_call_aktif").format(client.gagal, client.profil, chat_title, client.warn, title)
        )

    txt = langs("group_call_aktif").format(client.sukses, client.profil, chat_title, client.warn, title)
    try:
        await client.invoke(
            functions.phone.CreateGroupCall(
                peer=(await client.resolve_peer(chat_id)),
                random_id=random.randint(10000, 999999999),
                title=title,
            )
        )
        return await pros.edit(txt)
    except Exception as err:
        return await pros.edit(langs("error").format(client.gagal, str(err)))


async def stopvc_cmd(client, message, langs):

    args = message.command[1:]

    chat_id = None

    if len(args) == 0:
        chat_id = message.chat.id
    elif len(args) == 1:
        if args[0].startswith("@"):
            try:
                chat_id = (await client.get_chat(args[0])).id
            except Exception as er:
                return await message.edit_or_reply(langs("error").format(client.gagal, str(er)))
        elif args[0].startswith("-100"):
            chat_id = int(args[0])
        else:
            chat_id = message.chat.id
    elif len(args) == 1 and not args[0].startswith("@") and not args[0].startswith("-100"):
        chat_id = message.chat.id

    if chat_id is None:
        chat_id = message.chat.id

    pros = await animate_proses(message, client.proses, langs)

    try:
        chat = await client.get_chat(chat_id)
        title = chat.title
    except Exception:
        title = chat_id

    group_call = await client.get_call(chat_id)

    if not group_call:
        return await pros.edit(langs("group_call_dead").format(client.gagal))

    try:
        call = InputGroupCall(id=group_call.id, access_hash=group_call.access_hash)
        await client.invoke(DiscardGroupCall(call=call))
        return await pros.edit(langs("group_call_ended").format(client.sukses, client.profil, title))
    except Exception as e:
        return await pros.edit(langs("error").format(client.gagal, str(e)))


async def joinvc_cmd(client, message, langs):
    from pytgcalls.exceptions import NoActiveGroupCall

    try:
        args_text = message.text.split(" ", 1)[1] if len(message.command) > 1 else str(message.chat.id)
    except IndexError:
        return await message.edit_or_reply(langs("user_idiot").format(client.gagal))
    pros = await animate_proses(message, client.proses, langs)
    targets = [arg.strip() for arg in args_text.split(",") if arg.strip()]
    success = []
    failed = []
    all_buttons = []
    uniq = f"{str(uuid4())}"
    short = uniq.split("-")[0][:5]
    for target in targets:
        try:
            chat = await client.get_chat(target)
            if isinstance(chat, types.ChatPreview):
                chat = await client.join_chat(target)

            title = chat.title
            chat_id = chat.id
            ctx.state.set(chat_id, chat_id, {"title": title, "id": chat_id})
            group_call = await client.get_call(chat_id)
            if not group_call:
                failed.append(langs("no_acvc").format(client.gagal, title))
                continue
            await client.group_call.play(chat_id)
            await asyncio.sleep(1)
            await client.group_call.mute(chat_id)
            success.append(f"{client.sukses} **{title}**")
            all_buttons.append([(f"🎙 {title}", f"vctools menu {short} {chat_id}")])

        except ChatIdInvalid:
            failed.append(langs("vc_invalid").format(client.gagal, title))
        except NoActiveGroupCall:
            failed.append(langs("no_acvc").format(client.gagal, target))
        except Exception as e:
            failed.append(langs("error").format(client.gagal, str(e)))

    text = langs("jvc_result").format(client.warn)

    if success:
        text += langs("jvc_sukses").format(client.sukses) + "\n".join(success) + "\n\n"
    if failed:
        text += langs("jvc_gagal").format(client.gagal) + "\n".join(failed)
    if not all_buttons:
        return await message.edit_or_reply(text, disable_web_page_preview=True)
    is_log = await ctx.db.get_var(client.me.id, "GRUPLOG")
    logs = int(is_log) if is_log else client.me.id
    vctools_dict = {
        "success": success,
        "failed": failed,
        "text": text,
        "targets": targets,
    }
    ctx.state.set(short, short, vctools_dict)
    reply_markup = ikb(all_buttons)
    await pros.edit(text)
    try:
        return await ctx.bot.send_message(logs, text, disable_web_page_preview=True, reply_markup=reply_markup)
    except (PeerIdInvalid, ChannelPrivate, ChannelInvalid):
        if is_log:
            privileges = types.ChatPrivileges(
                can_manage_chat=True,
                can_delete_messages=True,
                can_manage_video_chats=True,
                can_restrict_members=True,
                can_promote_members=True,
                can_change_info=True,
                can_post_messages=True,
                can_edit_messages=True,
                can_manage_topics=True,
                can_post_stories=True,
                can_edit_stories=True,
                can_delete_stories=True,
                can_invite_users=True,
                can_pin_messages=True,
                is_anonymous=False,
            )
            try:
                await client.add_chat_members(int(is_log), ctx.bot.me.username)

                await client.promote_chat_member(
                    chat_id=int(is_log),
                    user_id=ctx.bot.me.username,
                    privileges=privileges,
                )
            except Exception:
                return


async def leavevc_cmd(client, message, langs):
    from pytgcalls.exceptions import NotInCallError

    try:
        args_text = message.text.split(" ", 1)[1] if len(message.command) > 1 else str(message.chat.id)
    except IndexError:
        return await message.edit_or_reply(langs("user_idiot").format(client.gagal))
    targets = [arg.strip() for arg in args_text.split(",") if arg.strip()]
    pros = await animate_proses(message, client.proses, langs)
    success = []
    failed = []

    for target in targets:
        try:
            chat = await client.get_chat(target)
            if isinstance(chat, types.ChatPreview):
                chat = await client.join_chat(target)
            chat_id = chat.id
            title = chat.title
            await client.group_call.leave_call(chat_id)
            success.append(f"{client.sukses}**{title}**")
        except NotInCallError:
            failed.append(langs("vcnot_in").format(client.gagal, target))
        except Exception as e:
            failed.append(langs("error").format(client.gagal, str(e)))
    text = langs("lvc_result").format(client.warn)
    if success:
        text += langs("jvc_sukses").format(client.sukses) + "\n".join(success) + "\n\n"
    if failed:
        text += langs("jvc_gagal").format(client.gagal) + "\n".join(failed)

    return await pros.edit(text)


async def listner_cmd(client, message, langs):

    pros = await animate_proses(message, client.proses, langs)

    chat = message.command[1] if len(message.command) > 1 else message.chat.id
    try:
        if isinstance(chat, int):
            chat_id = chat
        else:
            try:
                chat_info = await client.get_chat(chat)
            except Exception as er:
                return await pros.edit(langs("error").format(client.gagal, str(er)))
            chat_id = chat_info.id
        try:
            info = await client.get_chat(chat_id)
            title = info.title if info.title else f"{chat_id}"
        except Exception:
            title = f"{chat_id}"
        group_call = await client.get_call(info.id)
        if not group_call:
            return await pros.edit(langs("group_call_dead").format(client.gagal))
        try:
            call_title = group_call.title
            client.group_call.cache_peer(chat_id)
            participants = await client.group_call.get_participants(chat_id)
            mentions = []
            for participant in participants:
                user_id = participant.user_id
                try:
                    user = await client.get_users(user_id)
                    mention = user.mention
                    volume = participant.volume
                    status = (
                        langs("vctools_participant_mute") if participant.muted else langs("vctools_participant_speak")
                    )
                    mentions.append(f"<b>{mention} | status: <code>{status}</code> | volume: <code>{volume}</code></b>")
                except Exception as er:
                    mentions.append(langs("error").format(client.gagal, str(er)))

            total_participants = len(participants)
            if total_participants == 0:
                return await pros.edit(langs("no_participant").format(client.gagal))

            mentions_text = "\n".join(
                [
                    (f"➜ {mention}" if i < total_participants - 1 else f"╰➤ {mention}")
                    for i, mention in enumerate(mentions)
                ]
            )

            text = langs("vctools_listeners").format(
                client.sukses,
                client.owner,
                title,
                client.profil,
                total_participants,
                client.warn,
                call_title,
                mentions_text,
            )
            return await pros.edit(text)

        except Exception as e:
            return await pros.edit(langs("error").format(client.gagal, str(e)))
    except Exception as e:
        return await pros.edit(langs("error").format(client.gagal, str(e)))


async def vctitle_cmd(client, message, langs):

    chat_id = message.chat.id
    pros = await animate_proses(message, client.proses, langs)
    if len(message.command) < 2:
        return await pros.edit(langs("setvc_title_valid").format(client.gagal))
    title = message.text.split(maxsplit=1)[1]
    try:
        chat = await client.get_chat(chat_id)
    except Exception as er:
        return await pros.edit(langs("error").format(client.gagal, str(er)))
    chat_title = chat.title
    try:
        group_call = await client.get_call(chat_id)
        if not group_call:
            return await pros.edit(langs("group_call_dead").format(client.gagal))

        await client.invoke(
            functions.phone.EditGroupCallTitle(
                call=InputGroupCall(id=group_call.id, access_hash=group_call.access_hash),
                title=title,
            )
        )
        return await pros.edit(
            langs("setvc_title_sukses").format(client.sukses, client.profil, chat_title, client.warn, title)
        )
    except Exception as e:
        return await pros.edit(langs("error").format(client.gagal, str(e)))


async def joinos_cmd(client, message, langs):
    import pytgcalls

    proses = await animate_proses(message, client.proses, langs)
    target = message.command[1] if len(message.command) > 1 else message.chat.id
    sk = 0
    gl = 0
    try:
        for user_id in ctx.session.get_list():
            X = ctx.session.get_session(user_id)
            if X:
                try:
                    await X.group_call.start()
                except pytgcalls.exceptions.PyTgCallsAlreadyRunning:
                    pass
                try:
                    chat = await X.get_chat(target)
                except Exception:
                    continue
                if isinstance(chat, types.ChatPreview):
                    try:
                        chat = await X.join_chat(target)
                    except Exception:
                        continue
                chat_id = chat.id
                try:
                    await X.group_call.play(chat_id)
                    await X.group_call.mute(chat_id)
                    sk += 1
                except Exception:
                    gl += 1
                    continue
        return await proses.edit(
            langs("joinos_result").format(client.sukses, target, sk, gl, ctx.session.get_count()),
        )
    except Exception as e:
        return await proses.edit(langs("error").format(client.gagal, str(e)))


async def turunos_cmd(client, message, langs):
    import pytgcalls

    proses = await animate_proses(message, client.proses, langs)
    target = message.command[1] if len(message.command) > 1 else message.chat.id
    sk = 0
    gl = 0
    try:
        for user_id in ctx.session.get_list():
            X = ctx.session.get_session(user_id)
            if X:
                try:
                    await X.group_call.start()
                except pytgcalls.exceptions.PyTgCallsAlreadyRunning:
                    pass
                try:
                    chat = await X.get_chat(target)
                except Exception:
                    continue
                if isinstance(chat, types.ChatPreview):
                    try:
                        chat = await X.join_chat(target)
                    except Exception:
                        continue
                chat_id = chat.id
                try:
                    await X.group_call.leave_call(chat_id)
                    sk += 1
                except Exception:
                    gl += 1
                    continue
        return await proses.edit(
            langs("turunos_result").format(client.sukses, chat_id, sk, gl, ctx.session.get_count()),
        )
    except Exception as e:
        return await proses.edit(langs("error").format(client.gagal, str(e)))
