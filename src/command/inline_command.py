import asyncio
import html
import io
import random
import re
import traceback
from datetime import datetime, timedelta
from gc import get_objects
from time import time
from uuid import uuid4

import requests
from pyrogram import enums, raw
from pyrogram.errors import (
    ChatAdminRequired,
    UserNotParticipant,
    VoiceMessagesForbidden,
)
from pyrogram.helpers import ikb
from pyrogram.raw.functions import Ping
from pyrogram.raw.functions.channels import GetFullChannel
from pyrogram.raw.functions.users import GetFullUser
from pyrogram.types import (
    Chat,
    InlineQueryResultAnimation,
    InlineQueryResultArticle,
    InlineQueryResultCachedAnimation,
    InlineQueryResultCachedDocument,
    InlineQueryResultCachedPhoto,
    InlineQueryResultCachedSticker,
    InlineQueryResultCachedVideo,
    InlineQueryResultCachedVoice,
    InlineQueryResultPhoto,
    InlineQueryResultVideo,
    InputTextMessageContent,
    User,
)

from src.config import (
    API_BOTCAHX,
    API_MAELYN,
    BOT_NAME,
    DEFAULT_PREFIXES,
    HELPABLE,
    LOG_BACKUP,
    OWNER_ID,
    SUDO_OWNERS,
    URL_LOGO,
    USENAME_OWNER,
    ctx,
    ubot_prefixes,
)
from src.helpers import (
    HTML,
    ButtonUtils,
    ImageManipulator,
    Tools,
    WebSearch,
    auto_delete_message,
    format_views,
    get_time,
    paginate_categories,
    query_fonts,
    start_time,
)
from src.logs import logger

from .pmpermit_command import LIMIT, flood

imageman_helper = ImageManipulator()
MAX_CAPTION_LENGTH = 400

keywords_list = [
    "help",
    "calc",
    "google",
    "lk21",
    "youtube",
    "pinterest",
    "spotify",
    "tiktok",
]


def format_duration(seconds):
    durs = timedelta(seconds=seconds)
    total_seconds = int(durs.total_seconds())
    minutes = total_seconds // 60
    seconds = total_seconds % 60
    return f"{minutes}:{seconds:02d}"


async def inline_help_func(_, langs):
    def chunks(lst, n):
        for i in range(0, len(lst), n):
            yield lst[i : i + n]

    button_list = [(i, i, "switch_inline_query_current_chat") for i in keywords_list]

    keyboard = list(chunks(button_list, 4))

    buttons = ikb(keyboard)
    buttons_owner = ikb([[(langs("my_owner"), OWNER_ID, "user_id")]])
    answerss = [
        InlineQueryResultArticle(
            id=str(uuid4()),
            title=langs("inline_help_func")["title"],
            description=langs("inline_help_func")["desc"],
            input_message_content=InputTextMessageContent(langs("inline_help_func")["input_msg"]),
            thumb_url=URL_LOGO,
            reply_markup=buttons,
        ),
        InlineQueryResultArticle(
            id=str(uuid4()),
            title=langs("inline_help_func")["source_code"],
            description=langs("inline_help_func")["buy_source_code"],
            input_message_content=InputTextMessageContent(langs("inline_help_func")["here_my_owner"]),
            thumb_url=URL_LOGO,
            reply_markup=buttons_owner,
        ),
    ]
    return answerss


"""
Inline Execute
"""


async def inline_eval_func_(answers, inline_query, _):
    inline_query.query.removesuffix("#").rstrip()
    task_id = str(uuid4())[:8]
    buttons = ikb([[(">_", inline_query.from_user.id, "user_id")]])
    answers.append(
        InlineQueryResultArticle(
            title="Execute...",
            id=task_id,
            reply_markup=buttons,
            input_message_content=InputTextMessageContent("<code>...</code>", disable_web_page_preview=True),
        )
    )
    return answers


async def inline_eval_func_user(answers, inline_query, _):
    uniqid = inline_query.query.split()[1]
    datavar = ctx.state.get(uniqid, uniqid)
    if not datavar:
        return answers
    out = datavar["out"]
    datavar["final_output"]
    # code = datavar["code"]
    with io.BytesIO(str.encode(out)) as out_file:
        out_file.name = "DeadNote.txt"
        sent_msg = await ctx.bot.send_document(
            chat_id=LOG_BACKUP,
            document=out_file,
        )
        doc_file_id = sent_msg.document.file_id
        await ctx.task_manager.create_task(
            auto_delete_message(ctx.bot, LOG_BACKUP, sent_msg.id, delay=5), name=f"deleted_{sent_msg.id}"
        )
    buttons = ikb(
        [
            [
                ("exec", f"execeval:{uniqid}"),
                ("🗑 del", f"deleval:{uniqid}"),
            ],
        ]
    )
    answers.append(
        InlineQueryResultCachedDocument(
            title="eval inline",
            document_file_id=doc_file_id,
            caption=f"<code>{out[:756]}...</code>",
            reply_markup=buttons,
        )
    )
    return answers


"""
Inline Cancel
"""


async def inline_cancel(results, query, langs):
    try:
        taskid = query.query.split()[1]
        msg = langs("inline_running_tasks").format(taskid)
        buttons = [
            [(langs("btn_cancel_tasks").format(taskid), f"cancel_task {taskid}")],
            [(langs("btn_close"), f"close inline_cancel {taskid}")],
        ]
        results.append(
            InlineQueryResultArticle(
                id=str(uuid4()),
                title=langs("inline_running_tasks").format(taskid),
                input_message_content=InputTextMessageContent(msg, disable_web_page_preview=True),
                reply_markup=ikb(buttons),
            )
        )
        return results
    except Exception:
        raise


"""
APK CMD
"""


async def apkan1_cmd(client, message, langs):
    text = client.get_text(message)
    if not text:
        return await message.edit_or_reply(
            langs("give_url").format(client.gagal),
        )
    payload = {"search": text}
    url = "https://api.siputzx.my.id/api/apk/an1"
    response = await Tools.fetch.post(url, json=payload)
    if response.status_code != 200:
        return await message.edit_or_reply(langs("error_status").format(client.gagal, response.status_code))
    data = response.json()["data"]
    if len(data) == 0:
        return await message.edit_or_reply(langs("error_status").format(client.gagal, len(data)))
    uniq = f"{str(uuid4())}"
    ctx.state.set(uniq.split("-")[0], uniq.split("-")[0], data)
    try:
        inline = await ButtonUtils.send_inline_bot_result(
            message,
            message.chat.id,
            ctx.bot.me.username,
            f"inline_apkan1 {uniq.split('-')[0]}",
        )
        if inline:
            return await message.delete()
    except Exception as er:
        return await message.edit_or_reply(langs("error").format(client.gagal, str(er)))


async def apkmoddy_cmd(client, message, langs):
    text = client.get_text(message)
    if not text:
        return await message.edit_or_reply(langs("give_prompt").format(client.gagal))
    payload = {"search": text}
    url = "https://api.siputzx.my.id/api/apk/apkmody"
    response = await Tools.fetch.post(url, json=payload)
    if response.status_code != 200:
        return await message.edit_or_reply(langs(client.gagal, response.status_code))
    data = response.json()["data"]
    if len(data) == 0:
        return await message.edit_or_reply(langs("error_status").format(client.gagal, len(data)))
    uniq = f"{str(uuid4())}"
    ctx.state.set(uniq.split("-")[0], uniq.split("-")[0], data)
    try:
        inline = await ButtonUtils.send_inline_bot_result(
            message,
            message.chat.id,
            ctx.bot.me.username,
            f"inline_apkmoddy {uniq.split('-')[0]}",
        )
        if inline:
            return await message.delete()
    except Exception as er:
        return await message.edit_or_reply(langs("error").format(client.gagal, str(er)))


"""
DetCNN CMD
"""


async def detcnn_cmd(client, message, langs):
    url = "https://api.siputzx.my.id/api/berita/cnn"
    response = await Tools.fetch.post(url)
    if response.status_code == 200:
        data = response.json()["data"]
        uniq = f"{str(uuid4())}"
        ctx.state.set(uniq.split("-")[0], "news", data)
        try:
            inline = await ButtonUtils.send_inline_bot_result(
                message,
                message.chat.id,
                ctx.bot.me.username,
                f"inline_news {uniq.split('-')[0]}",
            )
            if inline:
                return await message.delete()
        except Exception as er:
            return await message.edit_or_reply(langs("error").format(client.gagal, str(er)))
    else:
        return await message.edit_or_reply(langs("error_status").format(client.gagal, response.status_code))


"""
INFO CMD
"""


async def infoinline_cmd(client, message, langs):
    reply = message.reply_to_message
    if reply:
        target = reply.from_user.id if reply.from_user else reply.sender_chat.id
    else:
        parts = message.text.split()
        if len(parts) > 1:
            target = parts[1].strip()
        else:
            target = message.from_user.id if message.from_user else message.chat.id
    try:
        await client.get_chat(target)
    except Exception as er:
        return await message.edit_or_reply(langs("error").format(client.gagal, str(er)))
    try:
        uniq = f"{str(uuid4())}"
        await ButtonUtils.send_inline_bot_result(
            message,
            message.chat.id,
            ctx.bot.me.username,
            f"inline_info {uniq.split('-')[0]} {id(message)}",
        )
    except Exception as er:
        return await message.edit_or_reply(langs("error").format(client.gagal, str(er)))


"""
GAME CMD
"""


async def game_cmd(client, message, langs):
    try:
        x = await client.get_inline_bot_results("gamee")
        msg = message.reply_to_message or message
        random_index = random.randint(0, len(x.results) - 1)
        return await client.send_inline_bot_result(
            message.chat.id,
            x.query_id,
            x.results[random_index].id,
            reply_to_message_id=msg.id,
        )
    except Exception as error:
        return await message.edit_or_reply(langs("error").format(client.gagal, str(error)))


"""
CATUR CMD
"""


async def catur_cmd(client, message, langs):

    try:
        x = await client.get_inline_bot_results("GameFactoryBot")
        msg = message.reply_to_message or message
        return await client.send_inline_bot_result(
            message.chat.id,
            x.query_id,
            x.results[0].id,
            reply_to_message_id=msg.id,
        )
    except Exception as error:
        return await message.edit_or_reply(langs("error").format(client.gagal, str(error)))


"""
FONT CMD
"""


async def font_cmd(client, message, langs):

    text = client.get_text(message)
    if not text:
        return await message.edit_or_reply(langs("reply_text").format(client.gagal))
    pros = await message.edit_or_reply(langs("proses_msg").format(client.proses))
    uniq = f"{str(uuid4())}"
    ctx.state.set(uniq.split("-")[0], "FONT", text)
    query = f"inline_font {uniq.split('-')[0]}"
    try:
        inline = await ButtonUtils.send_inline_bot_result(message, message.chat.id, ctx.bot.me.username, query)
        if inline:
            await pros.delete()
            return await message.delete()
    except Exception as error:
        return await pros.edit(langs("error").format(client.gagal, str(error)))


"""
DONGHUA CMD
"""


async def donghua_cmd(client, message, langs):
    try:
        url = f"https://api.maelyn.sbs/api/donghuafilm/lastupdate?apikey={API_MAELYN}"
        response = await Tools.fetch.get(url)
        if response.status_code == 200:
            data = response.json()["result"]
            uniq = f"{str(uuid4())}"
            ctx.state.set(uniq.split("-")[0], "donghua", data)
            try:
                inline = await ButtonUtils.send_inline_bot_result(
                    message,
                    message.chat.id,
                    ctx.bot.me.username,
                    f"inline_donghua {uniq.split('-')[0]}",
                )
                if inline:
                    return await message.delete()
            except Exception as er:
                return await message.edit_or_reply(langs("error").format(client.gagal, str(er)))
        else:
            return await message.edit_or_reply(langs("error_status").format(client.gagal, response.status_code))
    except Exception as er:
        return await message.edit_or_reply(langs("error").format(client.gagal, str(er)))


"""
COMIC CMD
"""


async def comic_cmd(client, message, langs):
    try:
        url = f"https://api.maelyn.sbs/api/komiku/lastupdate?apikey={API_MAELYN}"
        response = await Tools.fetch.get(url)
        if response.status_code == 200:
            data = response.json()["result"]
            uniq = f"{str(uuid4())}"
            ctx.state.set(uniq.split("-")[0], "comic", data)
            try:
                inline = await ButtonUtils.send_inline_bot_result(
                    message,
                    message.chat.id,
                    ctx.bot.me.username,
                    f"inline_comic {uniq.split('-')[0]}",
                )
                if inline:
                    return await message.delete()
            except Exception as er:
                return await message.edit_or_reply(langs("error").format(client.gagal, str(er)))
        else:
            return await message.edit_or_reply(langs("error_status").format(client.gagal, response.status_code))
    except Exception as er:
        return await message.edit_or_reply(langs("error").format(client.gagal, str(er)))


"""
INFO CARD CMD
"""


async def cardinfo_cmd(client, message, langs):

    reply = message.reply_to_message

    cmd = message.command[0]
    proses = await message.edit_or_reply(langs("proses_msg").format(client.proses))

    def get_target_id():
        if reply and reply.from_user:
            return reply.from_user.id
        try:
            return message.text.split()[1].strip()
        except (IndexError, AttributeError):
            return None

    target_id = get_target_id()
    if not target_id:
        return await proses.edit(langs("valid_user").format(client.gagal))
    if cmd == "pcard":
        try:
            user = await client.get_chat(target_id)
        except Exception as error:
            return await proses.edit(langs("error").format(client.gagal, str(error)))

        try:
            pfp_count = await client.get_chat_photos_count(user.id)
            sudo_users = await ctx.db.get_list_from_var(client.me.id, "SUDOERS")

            pfp_bytes = None
            if user.photo:
                pfp_io = await client.download_media(user.photo.big_file_id, in_memory=True)
                pfp_bytes = pfp_io.getvalue()

            full_name = f"{user.first_name or ''} {user.last_name or ''}".strip()
            card_bytes = await imageman_helper.create_profile_card(
                pfp_bytes=pfp_bytes,
                name=full_name or "Unknown",
                username=user.username,
                user_id=user.id,
                bio=user.bio or "Tidak ada bio.",
                pfp_count=pfp_count,
                is_sudo=(user.id in sudo_users),
            )

            card = io.BytesIO(card_bytes)
            card.name = "profile_card.png"
            await message.reply_photo(card)
            return await proses.delete()
        except Exception as error:
            logger.error(f"cardinfo_cmd (pcard): {traceback.format_exc()}")
            return await proses.edit(langs("error").format(client.gagal, str(error)))


"""
Inline ALIVE
"""


async def inline_cmd(client, message, langs):
    if len(message.command) < 2:
        uniq = f"{str(uuid4())}"
        query = f"alive {uniq.split('-')[0]}"
        try:
            inline = await ButtonUtils.send_inline_bot_result(message, message.chat.id, ctx.bot.me.username, query)
            if inline:
                return await message.delete()
        except Exception as error:
            return await message.edit_or_reply(langs("error").format(client.gagal, str(error)))
    else:
        command = message.command[1]
        if command == "media":
            if not message.reply_to_message:
                return await message.edit_or_reply(langs("reply_media").format(client.gagal))

            reply = message.reply_to_message
            if not reply.media:
                return await message.edit_or_reply(langs("reply_media").format(client.gagal))

            allowed_media_types = [
                enums.MessageMediaType.PHOTO,
                enums.MessageMediaType.VIDEO,
                enums.MessageMediaType.ANIMATION,
                enums.MessageMediaType.DOCUMENT,
                enums.MessageMediaType.AUDIO,
            ]

            if reply.media not in allowed_media_types:
                return await message.edit_or_reply(langs("unsupported_type").format(client.gagal))

            try:
                copy = await Tools.copy_or_download(client, message)
                sent = await client.send_message(ctx.bot.me.username, "/id ALIVE_MEDIA", reply_to_message_id=copy.id)
                await asyncio.sleep(1)
                await sent.delete()
                await copy.delete()
                type = ctx.state.get(client.me.id, "ALIVE_MEDIA")
                if not type:
                    return await message.edit_or_reply(langs("unsupported_type").format(client.gagal))

                value = {
                    "type": type["type"],
                    "file_id": type["file_id"],
                }

                await ctx.db.set_var(client.me.id, "ALIVE_PIC", value)
                return await message.edit_or_reply(
                    langs("media_to_text").format(client.sukses, reply.link, command),
                    disable_web_page_preview=True,
                )

            except Exception as e:
                return await message.edit_or_reply(langs("error").format(client.gagal, str(e)))

        elif command == "disable":
            await ctx.db.remove_var(client.me.id, "ALIVE_PIC")
            return await message.edit_or_reply(langs("alive_media_disable").format(client.gagal))


"""
CHATGPT CMD
"""


async def ask_cmd(client, message, langs):
    arg = client.get_text(message)
    if not arg:
        return await message.edit_or_reply(langs("give_prompt").format(client.gagal))
    uniq = f"{str(uuid4())}"
    data = {"prompt": arg, "idm": id(message), "client_id": client.me.id}
    ctx.state.set(uniq.split("-")[0], uniq.split("-")[0], data)
    proses = await message.edit_or_reply(langs("proses_msg").format(client.proses))
    try:
        inline = await ButtonUtils.send_inline_bot_result(
            message,
            message.chat.id,
            ctx.bot.me.username,
            f"inline_chatai {uniq.split('-')[0]}",
        )
        if inline:
            return await proses.delete()
    except Exception as er:
        return await proses.edit(langs("error").format(client.gagal, str(er)))


"""
CAT CMD
"""


async def cat_cmd(client, message, langs):
    try:
        uniq = f"{str(uuid4())}"
        inline = await ButtonUtils.send_inline_bot_result(
            message,
            message.chat.id,
            ctx.bot.me.username,
            f"inline_cat {uniq.split('-')[0]}",
        )
        if inline:
            return await message.delete()
    except Exception as er:
        return await message.edit_or_reply(langs("error").format(client.gagal, str(er)))


"""
BOLA CMD
"""


async def bola_cmd(client, message, langs):
    try:
        uniq = f"{str(uuid4())}"
        inline = await ButtonUtils.send_inline_bot_result(
            message,
            message.chat.id,
            ctx.bot.me.username,
            f"inline_bola {uniq.split('-')[0]}",
        )
        if inline:
            return await message.delete()
    except Exception as er:
        return await message.edit_or_reply(langs("error").format(client.gagal, str(er)))


"""
Inline Set Topic
"""


async def inline_settopic(results, inline, langs):
    uniq = str(inline.query.split()[1])
    data_inline = ctx.state.get(uniq, "chose_topic")
    if not data_inline:
        return results

    try:
        client_id = int(data_inline["client_id"])
        client = ctx.session.get_session(client_id)
        if not client:
            return results

        chat = int(data_inline["chat_id"])
        per_page = 50
        page = 0
        keyboard = []
        row = []
        title, data = await client.parse_topic(chat)

        try:
            sliced = data[page * per_page : (page + 1) * per_page]
            caption = langs("inline_set_topic")["topic_list"].format(title)

            topics_data = {}
            for idx, topic in enumerate(sliced):
                topics_data[str(idx + 1)] = {"id": topic["id"], "title": topic["title"], "chat_id": chat}
            parsed_data = {
                "chat_id": chat,
                "client_id": client_id,
                "topics": topics_data,
            }
            ctx.state.set(f"topics_{uniq}", "topics_data", parsed_data)

            for idx, topic in enumerate(sliced):
                caption += f"<b>{idx + 1}. {topic['title']}</b>\n"
                button = (
                    str(idx + 1),
                    f"seltopic_{uniq}_{idx + 1}",
                    "callback_data",
                )
                row.append(button)
                if (idx + 1) % 5 == 0:
                    keyboard.append(row)
                    row = []

            if row:
                keyboard.append(row)

            cancel_button = [(langs("btn_close"), f"close inline_settopic {uniq}")]
            keyboard.append(cancel_button)

            reply_markup = ikb(keyboard)
            caption += langs("inline_set_topic")["total_topic"].format(len(data))

        except Exception:
            raise

        results.append(
            InlineQueryResultArticle(
                id=str(uuid4()),
                title=langs("inline_set_topic")["inline_title"],
                input_message_content=InputTextMessageContent(caption),
                reply_markup=reply_markup,
                description=langs("inline_set_topic")["inline_title"],
            )
        )
        return results

    except Exception:
        raise


"""
Inline Info
"""


async def inline_info(results, inline, langs):
    str(inline.query.split()[1])
    _id = inline.query.split()[2]
    try:
        message = next((obj for obj in get_objects() if id(obj) == int(_id)), None)
        if not message:
            return results

        client = message._client
        from_user = None
        from_user_id, from_user_name, user = Tools.extract_user(message)
        small_user = None
        full_user = None
        creation_date = "-"
        dc_id = "-"
        gbanned = False
        is_bot = False
        premium = False

        try:
            if user or isinstance(user, User):
                from_user = await client.invoke(GetFullUser(id=(await client.resolve_peer(from_user_id))))
                if from_user:
                    await client.unblock_user("creationdatebot")
                    xin = await client.resolve_peer("creationdatebot")
                    try:
                        created = await Tools.interact_with(
                            await client.send_message("creationdatebot", f"/id {user.id}")
                        )
                        creation_date = created.text
                    except Exception:
                        creation_date = "-"
                    Tools.interact_with_to_delete.clear()
                    small_user = from_user.users[0]
                    full_user = from_user.full_user
                    dc_id = getattr(small_user.photo, "dc_id", "-")
                    gbanned = small_user.id in await ctx.db.get_list_from_var(client.me.id, "GBANNED")
                    is_bot = small_user.bot
                    premium = small_user.premium
                    from_user = User._parse(client, small_user)
                    await client.invoke(raw.functions.messages.DeleteHistory(peer=xin, max_id=0, revoke=True))
        except Exception:
            from_user = None

        if not from_user:
            try:
                from_user = await client.invoke(GetFullChannel(channel=(await client.resolve_peer(from_user_id))))
                small_user = from_user.chats[0]
                full_user = from_user.full_chat
                dc_id = getattr(full_user.chat_photo, "dc_id", "-")
                from_user = Chat._parse_channel_chat(client, small_user)
            except Exception:
                from_user = None

        first_name = getattr(from_user, "title", getattr(from_user, "first_name", " "))
        last_name = getattr(from_user, "last_name", "")
        username = from_user.username or ""

        if isinstance(from_user, User):
            msg = langs("inline_info")["info_msg_user"].format(
                from_user.id, first_name, last_name, from_user.id, dc_id, creation_date, is_bot, gbanned, premium
            )
            buttons = ikb(
                [
                    [
                        (
                            langs("btn_user_link"),
                            f"https://t.me/{username}" if username else from_user_id,
                            "url" if username else "user_id",
                        ),
                        (langs("btn_user_bio"), f"getbio_{from_user.id}"),
                    ],
                ]
            )
        elif isinstance(from_user, Chat):
            msg = langs("inline_info")["info_msg_chat"].format(full_user.id, first_name, dc_id, from_user.id)
            buttons = ikb(
                [
                    [
                        (
                            langs("btn_chat_link"),
                            (f"https://t.me/{username}" if username else f"https://t.me/c/{full_user.id}"),
                            "url",
                        ),
                        (langs("btn_chat_bio"), f"getbio_{from_user.id}"),
                    ],
                ]
            )

        if getattr(full_user, "about", None):
            ctx.state.set(from_user.id, "bio", full_user.about)

        if getattr(full_user, "common_chats_count", None):
            msg += langs("inline_info")["info_same_group"].format(full_user.common_chats_count)

        if isinstance(from_user, User) and message.chat.type in [
            enums.ChatType.SUPERGROUP,
            enums.ChatType.CHANNEL,
        ]:
            try:
                chat_member_p = await message.chat.get_member(small_user.id)
                joined_date = (chat_member_p.joined_date or datetime.fromtimestamp(time())).strftime(
                    "%d-%m-%Y %H:%M:%S"
                )
                msg += langs("inline_info")["info_join_date"].format(joined_date)
            except UserNotParticipant:
                pass
            except ChatAdminRequired:
                msg += langs("inline_info")["info_join_date"].format("-")

        if len(msg) < 334:
            polos = getattr(full_user, "settings", getattr(full_user, "available_reactions", None))
            if polos:
                msg += langs("inline_info")["info_chat_react"].format(len(polos))

        if getattr(full_user, "online_count", None):
            msg += langs("inline_info")["info_chat_online"].format(full_user.online_count)

        if getattr(full_user, "pinned_msg_id", None):
            url_pin = (
                f"tg://openmessage?user_id={full_user.id}&message_id={full_user.pinned_msg_id}"
                if isinstance(full_user, raw.types.UserFull)
                else f"https://t.me/c/{full_user.id}/{full_user.pinned_msg_id}"
            )
            msg += langs("inline_info")["info_chat_pinned"].format(url_pin)

        if getattr(full_user, "linked_chat_id", None):
            msg += langs("inline_info")["info_chat_linked"].format(full_user.linked_chat_id)
        msg += "</blockquote>"
        results.append(
            InlineQueryResultArticle(
                id=str(uuid4()),
                title="Inline Info",
                input_message_content=InputTextMessageContent(msg),
                reply_markup=buttons,
            )
        )
        return results

    except Exception:
        raise


"""
Inline ChatGpt
"""


async def inline_chatai(results, inline, langs):
    uniq = str(inline.query.split()[1])
    msg = langs("inline_chatgpt")
    buttons = ikb(
        [
            [
                (langs("btn_chatgpt_text"), f"chatgpt_normal_{uniq}"),
            ],
            [(langs("btn_chatgpt_audio"), f"chatgpt_audio_{uniq}")],
        ]
    )
    results.append(
        InlineQueryResultArticle(
            id=str(uuid4()),
            title="Inline Chat AI",
            input_message_content=InputTextMessageContent(msg),
            reply_markup=(buttons),
        )
    )
    return results


"""
Inline Comic
"""


async def inline_comic(results, inline, langs):
    uniq = str(inline.query.split()[1])
    data = ctx.state.get(uniq, "comic")
    try:
        buttons = ikb([[(langs("btn_play_next"), f"restcomic_1_{uniq}")]])
        title = data[0].get("title")
        chapter = data[0].get("chapters", [{}])[0]
        episode = chapter.get("title", "-")
        date = chapter.get("date", "-")
        chapter_url = chapter.get("url", "")
        if "https://komiku.id" in chapter_url and not chapter_url.startswith("https://komiku.id/"):
            chapter_url = chapter_url.replace("https://komiku.id", "https://komiku.id/")

        judul = langs("inline_comic").format(title, episode, chapter_url, date)
        results.append(
            InlineQueryResultArticle(
                id=str(uuid4()),
                input_message_content=InputTextMessageContent(judul),
                title="Inline Comic",
                reply_markup=buttons,
            )
        )
        return results
    except Exception:
        raise


"""
Inline Donghua
"""


async def inline_donghua(results, inline, langs):
    uniq = str(inline.query.split()[1])
    data = ctx.state.get(uniq, "donghua")
    try:
        buttons = ikb([[(langs("btn_play_next"), f"restdonghua_1_{uniq}")]])
        title = data[0].get("title")
        episode = data[0].get("episode")
        target = data[0].get("cover")
        url = data[0].get("url")
        judul = langs("inline_donghua").format(title, episode, url)
        results.append(
            InlineQueryResultPhoto(
                photo_url=target,
                caption=judul,
                title="Inline Donghua",
                reply_markup=buttons,
            )
        )
        return results
    except Exception:
        raise


"""
Inline Anime
"""


async def inline_anime(results, inline, langs):
    uniq = str(inline.query.split()[1])
    data = ctx.state.get(uniq, "anime")
    data = data["anime"]
    try:
        buttons = ikb(
            [
                [(langs("btn_play_next"), f"restanime_1_{uniq}")],
            ]
        )
        title = data[0].get("title", "-")
        thumb = data[0].get("thumbnail", "-")
        episode = data[0].get("episode", "-")
        release = data[0].get("release", "-")
        link = data[0].get("link", "-")
        caption = langs("inline_anime").format(title, episode, release, link)
        results.append(
            InlineQueryResultPhoto(
                photo_url=thumb,
                caption=caption,
                title="Inline Anime",
                reply_markup=buttons,
            )
        )
        return results
    except Exception:
        raise


"""
Inline News
"""


async def inline_news(results, inline, langs):
    uniq = str(inline.query.split()[1])
    data = ctx.state.get(uniq, "news")
    try:
        buttons = ikb(
            [
                [(langs("btn_link_web"), f"{data[0]['link']}", "url")],
                [(langs("btn_play_next"), f"news_1_{uniq}")],
            ]
        )
        date = data[0].get("time", "-")
        foto = data[0]["image_thumbnail"] or URL_LOGO
        content = data[0]["content"]
        clean_content = content[:500]
        judul = langs("inline_news").format(data[0]["title"], date, clean_content)
        results.append(
            InlineQueryResultPhoto(
                photo_url=foto,
                caption=judul,
                title="Inline News",
                reply_markup=buttons,
            )
        )
        return results
    except Exception:
        raise


"""
Inline Apk
"""


async def inline_apkan1(results, inline, langs):
    uniq = str(inline.query.split()[1])
    data = ctx.state.get(uniq, uniq)
    if len(data) == 0:
        return results
    try:
        title = data[0].get("title")
        link = data[0].get("link")
        thumbnail = data[0].get("image")
        _type = data[0].get("type")
        developer = data[0].get("developer")
        rating = data[0]["rating"]
        msg = langs("inline_apkan1").format(
            title, developer, rating.get("value", "-"), rating.get("percentage", "-"), _type
        )
        buttons = ikb([[(langs("btn_link_web"), link, "url")], [(langs("btn_play_next"), f"an1cb_1_{uniq}")]])
        results.append(
            InlineQueryResultPhoto(
                photo_url=thumbnail,
                caption=msg,
                title="Inline Apkinfo",
                reply_markup=buttons,
            )
        )
        return results
    except Exception:
        raise


async def inline_apkmoddy(results, inline, langs):
    uniq = str(inline.query.split()[1])
    data = ctx.state.get(uniq, uniq)
    if len(data) == 0:
        return results
    try:
        title = data[0].get("title")
        link = data[0].get("link")
        thumbnail = data[0].get("icon")
        genre = data[0].get("genre")
        rating = data[0]["rating"]
        msg = langs("inline_apk_moddy").format(title, rating.get("value", "-"), rating.get("percentage", "-"), genre)
        buttons = ikb([[(langs("btn_link_web"), link, "url")], [(langs("btn_play_next"), f"moddycb_1_{uniq}")]])
        results.append(
            InlineQueryResultPhoto(
                photo_url=thumbnail,
                caption=msg,
                title="Inline Apkinfo",
                reply_markup=buttons,
            )
        )
        return results
    except Exception:
        raise


"""
Inline Bola
"""


async def inline_bola(resultss, inline_query, langs):
    url = f"https://api.maelyn.sbs/api/jadwalbola?apikey={API_MAELYN}"
    result = await Tools.fetch.get(url)
    uniq = str(inline_query.query.split()[1])
    if result.status_code != 200:
        raise
    data = result.json()
    if data["status"] == "Success":
        buttons = []
        temp_row = []
        ctx.state.set(uniq, "jadwal_bola", data["result"])
        for liga_date in data["result"]:
            button = (
                liga_date["LigaDate"],
                f"bola_matches {uniq} {liga_date['LigaDate']}",
            )
            temp_row.append(button)

            if len(temp_row) == 3:
                buttons.append(temp_row)
                temp_row = []

        if temp_row:
            buttons.append(temp_row)
        last_row = [
            (langs("btn_back"), f"bola_date {uniq}", "callback_data"),
        ]
        buttons.append(last_row)
        keyboard = ikb(buttons)

        resultss.append(
            InlineQueryResultArticle(
                id=str(uuid4()),
                title="Football Schedule",
                reply_markup=keyboard,
                input_message_content=InputTextMessageContent(langs("inline_bola")),
            )
        )
    return resultss


"""
Inline Cat
"""


async def inline_cat(result, inline_query, langs):
    uniq = str(inline_query.query.split()[1])
    buttons = ikb(
        [
            [(langs("btn_refresh"), f"refresh_cat_{uniq}")],
        ]
    )
    r = requests.get("https://api.thecatapi.com/v1/images/search")
    if r.status_code == 200:
        data = r.json()
        cat_url = data[0]["url"]
        if cat_url.endswith(".gif"):
            result.append(
                InlineQueryResultAnimation(
                    animation_url=cat_url,
                    title="cat Inline!",
                    reply_markup=buttons,
                    caption="<blockquote><b>Meow 😽</b></blockquote>",
                )
            )
        else:
            result.append(
                InlineQueryResultPhoto(
                    photo_url=cat_url,
                    title="cat Inline!",
                    reply_markup=buttons,
                    caption="<blockquote><b>Meow 😽</b></blockquote>",
                )
            )

    return result


"""
Inline Font
"""


async def inline_font(result, inline_query, langs):
    get_id = str(inline_query.query.split()[1])

    keyboard = ButtonUtils.create_font_keyboard(query_fonts[0], get_id, current_batch=0)

    buttons = ikb(keyboard)
    result.append(
        InlineQueryResultArticle(
            id=str(uuid4()),
            title="Font Inline!",
            reply_markup=buttons,
            input_message_content=InputTextMessageContent(langs("inline_font")),
        )
    )
    return result


"""
Inline Send 
"""


async def send_inline(result, _, langs, user_id):
    try:
        _id = ctx.state.get(user_id, "inline_send")
        message = next((obj for obj in get_objects() if id(obj) == int(_id)), None)
        if message:
            button = message.reply_to_message.reply_markup
            caption = message.reply_to_message.text or message.reply_to_message.caption or ""
            entities = message.reply_to_message.entities or message.reply_to_message.caption_entities or ""
            if (
                message.reply_to_message.media
                and message.reply_to_message.media != enums.MessageMediaType.WEB_PAGE_PREVIEW
            ):
                client = message._client
                reply = message.reply_to_message
                copy = await reply.copy(ctx.bot.me.username)
                sent = await client.send_message(ctx.bot.me.username, "/id send_media", reply_to_message_id=copy.id)
                await asyncio.sleep(1)
                await sent.delete()
                await copy.delete()
                data = ctx.state.get(user_id, "send_media")
                file_id = str(data["file_id"])
                type = str(data["type"])
                type_mapping = {
                    "photo": InlineQueryResultCachedPhoto,
                    "video": InlineQueryResultCachedVideo,
                    "animation": InlineQueryResultCachedAnimation,
                    "audio": InlineQueryResultCachedDocument,
                    "document": InlineQueryResultCachedDocument,
                    "sticker": InlineQueryResultCachedPhoto,
                    "voice": InlineQueryResultCachedVoice,
                }
                result_class = type_mapping[type]
                kwargs = {
                    "id": str(uuid4()),
                    "caption": caption,
                    "reply_markup": button,
                    "caption_entities": entities,
                }

                if type == "photo":
                    kwargs["photo_file_id"] = file_id
                elif type == "video":
                    kwargs.update({"video_file_id": file_id, "title": "Video with Button"})
                elif type == "animation":
                    kwargs["animation_file_id"] = file_id
                elif type == "audio":
                    kwargs.update({"document_file_id": file_id, "title": "Document with Button"})
                elif type == "document":
                    kwargs.update({"document_file_id": file_id, "title": "Document with Button"})
                elif type == "sticker":
                    kwargs["photo_file_id"] = file_id
                elif type == "voice":
                    kwargs.update({"voice_file_id": file_id, "title": "Voice with Button"})

                result.append(result_class(**kwargs))
            else:
                result.append(
                    InlineQueryResultArticle(
                        id=str(uuid4()),
                        title="Send Inline!",
                        reply_markup=button,
                        input_message_content=InputTextMessageContent(caption, entities=entities),
                    )
                )
        return result
    except Exception:
        logger.error(f"ERROR: {traceback.format_exc()}")


"""
Inline Maker Button
"""


async def button_inline(result, inline_query, langs):
    uniqs = inline_query.query.split()[1]
    user_id = inline_query.from_user.id
    try:
        data = ctx.state.get(uniqs, uniqs)
        if data["type"] == "text":
            text, bts = ButtonUtils.parse_msg_buttons(data["result"])
            button = await ButtonUtils.create_inline_keyboard(bts, user_id)
            result.append(
                InlineQueryResultArticle(
                    title="Text Button!",
                    input_message_content=InputTextMessageContent(text, disable_web_page_preview=True),
                    reply_markup=button,
                )
            )
            return result
        file_id = data["file_id"]
        type = data["type"]
        text, bts = ButtonUtils.parse_msg_buttons(data["result"])
        button = await ButtonUtils.create_inline_keyboard(bts, user_id)
        type_mapping = {
            "photo": InlineQueryResultCachedPhoto,
            "video": InlineQueryResultCachedVideo,
            "animation": InlineQueryResultCachedAnimation,
            "audio": InlineQueryResultCachedDocument,
            "document": InlineQueryResultCachedDocument,
            "sticker": InlineQueryResultCachedSticker,
            "voice": InlineQueryResultCachedVoice,
        }

        if type in type_mapping:
            result_class = type_mapping[type]
            kwargs = {
                "caption": text,
                "reply_markup": button,
            }

            if type == "photo":
                kwargs["photo_file_id"] = file_id
            elif type == "video":
                kwargs.update({"video_file_id": file_id, "title": "Video with Button"})
            elif type == "animation":
                kwargs["animation_file_id"] = file_id
            elif type == "audio":
                kwargs.update({"document_file_id": file_id, "title": "Document with Button"})
            elif type == "document":
                kwargs.update({"document_file_id": file_id, "title": "Document with Button"})
            elif type == "sticker":
                kwargs["sticker_file_id"] = file_id
            elif type == "voice":
                kwargs.update({"voice_file_id": file_id, "title": "Voice with Button"})

            result.append(result_class(**kwargs))
        return result
    except Exception:
        raise


"""
Inline Help
"""


async def get_inline_help(result, inline_query, langs):

    try:
        user_id = inline_query.from_user.id
        prefix = ubot_prefixes.get(user_id, DEFAULT_PREFIXES)
        plan = await ctx.db.get_var(user_id, "plan")
        plan_teks = None
        lang = ctx.bot._client_langs.get(user_id, "id")
        if plan == "is_pro":
            visible_helpable = HELPABLE
            plan_teks = langs("plan_pro")
        elif plan == "basic":
            visible_helpable = {name: data for name, data in HELPABLE.items() if not data["is_pro"]}
            plan_teks = langs("plan_basic")
        elif plan == "lite":
            visible_helpable = {
                name: data for name, data in HELPABLE.items() if not data["is_pro"] and not data["is_basic"]
            }
            plan_teks = langs("plan_lite")
        else:
            visible_helpable = HELPABLE
            plan_teks = langs("plan_pro")
        text_help = await ctx.db.get_var(user_id, "text_help") or f"**🤖 {BOT_NAME} - {USENAME_OWNER}**"
        total_categories = len(set([data["strings"][lang]["category"] for data in visible_helpable.values()]))
        full = f"<a href=tg://user?id={inline_query.from_user.id}>{inline_query.from_user.first_name} {inline_query.from_user.last_name or ''}</a>"
        msg = langs("plan_help").format(
            full, plan_teks, " ".join(prefix), len(visible_helpable), total_categories, text_help
        )
        media = await ctx.db.get_var(user_id, "HELP_LOGO")
        if media:
            file_id = str(media["file_id"])
            type = str(media["type"])
            type_mapping = {
                "photo": InlineQueryResultCachedPhoto,
                "video": InlineQueryResultCachedVideo,
                "animation": InlineQueryResultCachedAnimation,
                "audio": InlineQueryResultCachedDocument,
                "document": InlineQueryResultCachedDocument,
                "sticker": InlineQueryResultCachedDocument,
                "voice": InlineQueryResultCachedVoice,
            }
            result_class = type_mapping[type]
            kwargs = {
                "id": str(uuid4()),
                "reply_markup": ikb(paginate_categories(0, visible_helpable, "help", lang)),
            }
            if type == "photo":
                kwargs["caption"] = msg
                kwargs["photo_file_id"] = file_id
            elif type == "video":
                kwargs["caption"] = msg
                kwargs["video_file_id"] = file_id
                kwargs["title"] = "Video with Button"
            elif type == "animation":
                kwargs["caption"] = msg
                kwargs["animation_file_id"] = file_id
            elif type in ["audio", "document"]:
                kwargs["caption"] = msg
                kwargs["document_file_id"] = file_id
                kwargs["title"] = f"{type.capitalize()} with Button"
            elif type == "sticker":
                kwargs["caption"] = msg
                kwargs["document_file_id"] = file_id
                kwargs["title"] = f"{type.capitalize()} with Button"
            elif type == "voice":
                kwargs["caption"] = msg
                kwargs["voice_file_id"] = file_id
                kwargs["title"] = "Voice with Button"

            result_obj = result_class(**kwargs)
            result.append(result_obj)
        else:
            result.append(
                InlineQueryResultArticle(
                    id=str(uuid4()),
                    title="Help Menu!",
                    description=" Command Help",
                    thumb_url=URL_LOGO,
                    reply_markup=ikb(paginate_categories(0, visible_helpable, "help", lang)),
                    input_message_content=InputTextMessageContent(msg),
                )
            )
        return result
    except Exception:
        raise


"""
Inline Alive
"""


async def alive_inline(result, inline_query, langs):
    try:
        uniq = str(inline_query.query.split()[1])
        self = inline_query.from_user.id
        pmper = None
        status = None
        start = datetime.now()
        ping = (datetime.now() - start).microseconds / 1000
        upnya = await get_time((time() - start_time))
        me = ctx.session.get_session(self)
        try:
            peer = ctx.cache_chats._user_chats_cache[self]
            users = len(peer["private"])
            group = len(peer["group"])
        except Exception:
            users = random.randrange(await me.get_dialogs_count())
            group = random.randrange(await me.get_dialogs_count())
        await me.invoke(Ping(ping_id=0))
        seles = await ctx.db.get_list_from_var(ctx.bot.me.id, "SELLER")
        if self in SUDO_OWNERS:
            status = langs("inline_alive")["status_admin"]
        elif self in seles:
            status = langs("inline_alive")["status_seller"]
        else:
            status = langs("inline_alive")["status_member"]
        cekpr = await ctx.db.get_var(self, "PMPERMIT")
        if cekpr:
            pmper = "enable"
        else:
            pmper = "disable"
        get_exp = await ctx.db.get_expired_date(self)
        exp = get_exp.strftime("%d-%m-%Y")
        plan = await ctx.db.get_var(self, "plan")
        is_pro = "pro" if plan == "is_pro" else plan
        msge = langs("inline_alive")["inline_msg"].format(
            BOT_NAME,
            status,
            me.me.dc_id,
            is_pro,
            str(ping).replace(".", ","),
            pmper,
            users,
            group,
            ctx.session.get_count(),
            upnya,
            exp,
        )
        button = ikb([[(langs("btn_close"), f"close alive {uniq}")]])
        media = await ctx.db.get_var(self, "ALIVE_PIC")
        if media:
            file_id = str(media["file_id"])
            type = str(media["type"])
            type_mapping = {
                "photo": InlineQueryResultCachedPhoto,
                "video": InlineQueryResultCachedVideo,
                "animation": InlineQueryResultCachedAnimation,
                "audio": InlineQueryResultCachedDocument,
                "document": InlineQueryResultCachedDocument,
                "sticker": InlineQueryResultCachedDocument,
                "voice": InlineQueryResultCachedVoice,
            }
            result_class = type_mapping[type]
            kwargs = {
                "id": str(uuid4()),
                "reply_markup": button,
            }
            if type == "photo":
                kwargs["caption"] = msge
                kwargs["photo_file_id"] = file_id
            elif type == "video":
                kwargs["caption"] = msge
                kwargs["video_file_id"] = file_id
                kwargs["title"] = "Video with Button"
            elif type == "animation":
                kwargs["caption"] = msge
                kwargs["animation_file_id"] = file_id
            elif type in ["audio", "document"]:
                kwargs["caption"] = msge
                kwargs["document_file_id"] = file_id
                kwargs["title"] = f"{type.capitalize()} with Button"
            elif type == "sticker":
                kwargs["caption"] = msge
                kwargs["document_file_id"] = file_id
                kwargs["title"] = f"{type.capitalize()} with Button"
            elif type == "voice":
                kwargs["caption"] = msge
                kwargs["voice_file_id"] = file_id
                kwargs["title"] = "Voice with Button"

            result_obj = result_class(**kwargs)
            result.append(result_obj)
        else:
            result.append(
                InlineQueryResultArticle(
                    id=str(uuid4()),
                    title=BOT_NAME,
                    description="Get Alive Of Bot.",
                    input_message_content=InputTextMessageContent(msge),
                    thumb_url=URL_LOGO,
                    reply_markup=button,
                )
            )
        return result
    except Exception:
        raise


"""
Inline Notes
"""


async def get_inline_note(result, inline_query, _langs):
    uniqs = str(inline_query.query.split()[1])
    data_state = ctx.state.get(uniqs, uniqs)
    if not data_state:
        return
    note = str(data_state["note_name"])
    client_id = int(data_state["client_id"])
    msgid = int(data_state["msgid"])
    chatid = int(data_state["chatid"])
    noteval = await ctx.db.get_var(client_id, note, "notes")
    userbot = ctx.session.get_session(client_id)
    message = await userbot.get_messages(chatid, msgid)
    try:
        tks = noteval["result"].get("text")
        type = noteval["type"]
        file_id = noteval["file_id"]
        note, button = ButtonUtils.parse_msg_buttons(tks)
        teks = await Tools.escape_filter(message, note, Tools.parse_words, target_chat_id=None)
        button = await ButtonUtils.create_inline_keyboard(button, uniqs)
        close_button = ikb([[(_langs("btn_close"), f"close inline_notes {uniqs}")]])
        for row in close_button.inline_keyboard:
            button.inline_keyboard.append(row)
        if type != "text":
            type_mapping = {
                "photo": InlineQueryResultCachedPhoto,
                "video": InlineQueryResultCachedVideo,
                "animation": InlineQueryResultCachedAnimation,
                "audio": InlineQueryResultCachedDocument,
                "document": InlineQueryResultCachedDocument,
                "sticker": InlineQueryResultCachedPhoto,
                "voice": InlineQueryResultCachedVoice,
            }
            result_class = type_mapping[type]
            kwargs = {
                "id": str(uuid4()),
                "caption": teks,
                "reply_markup": button,
                "parse_mode": enums.ParseMode.HTML,
            }

            if type == "photo":
                kwargs["photo_file_id"] = file_id
            elif type == "video":
                kwargs.update({"video_file_id": file_id, "title": "Video with Button"})
            elif type == "animation":
                kwargs["animation_file_id"] = file_id
            elif type == "audio":
                kwargs.update({"document_file_id": file_id, "title": "Document with Button"})
            elif type == "document":
                kwargs.update({"document_file_id": file_id, "title": "Document with Button"})
            elif type == "sticker":
                kwargs["photo_file_id"] = file_id
            elif type == "voice":
                kwargs.update({"voice_file_id": file_id, "title": "Voice with Button"})

            result.append(result_class(**kwargs))
        else:
            result.append(
                InlineQueryResultArticle(
                    id=str(uuid4()),
                    title="Send Inline!",
                    reply_markup=button,
                    input_message_content=InputTextMessageContent(
                        teks,
                        parse_mode=enums.ParseMode.HTML,
                    ),
                )
            )
        return result
    except Exception:
        raise


"""
Inline Chrod
"""


async def inline_chord(results, inline, langs):
    try:
        uniq = str(inline.query.split()[1])
    except IndexError:
        return results

    data = ctx.state.get(uniq, "chord") or []
    if not data:
        return results

    caption = langs("inline_chord")["header"]
    for idx, song in enumerate(data):
        caption += langs("inline_chord")["msg"].format(idx + 1, song["title"], song["artist"], song["link"])
    caption += "</blockquote>"

    buttons = ButtonUtils.build_buttons(data, uniq, "viewchord_", "inline_chord", langs)
    results.append(
        InlineQueryResultArticle(
            id=str(uuid4()),
            title="🎸 Inline Chord Result",
            input_message_content=InputTextMessageContent(caption, disable_web_page_preview=True),
            reply_markup=buttons,
        )
    )
    return results


"""
Inline Afk
"""


async def inline_afk(result, inline_query, langs):
    user_id = inline_query.from_user.id
    _id = ctx.state.get(user_id, "afk")
    message = next((obj for obj in get_objects() if id(obj) == int(_id)), None)
    data_afk = await ctx.db.get_var(user_id, "AFK")
    if not data_afk:
        return
    try:
        text = data_afk["result"]
        type = data_afk["type"]
        file_id = data_afk["file_id"]
        one, button = ButtonUtils.parse_msg_buttons(text)
        teks = await Tools.escape_filter(message, one, Tools.parse_words, target_chat_id=None)
        button = await ButtonUtils.create_inline_keyboard(button)
        if type != "text":
            type_mapping = {
                "photo": InlineQueryResultCachedPhoto,
                "video": InlineQueryResultCachedVideo,
                "animation": InlineQueryResultCachedAnimation,
                "audio": InlineQueryResultCachedDocument,
                "document": InlineQueryResultCachedDocument,
                "sticker": InlineQueryResultCachedPhoto,
                "voice": InlineQueryResultCachedVoice,
            }
            result_class = type_mapping[type]
            kwargs = {
                "id": str(uuid4()),
                "caption": teks,
                "reply_markup": button,
                "parse_mode": enums.ParseMode.HTML,
            }

            if type == "photo":
                kwargs["photo_file_id"] = file_id
            elif type == "video":
                kwargs.update({"video_file_id": file_id, "title": "Video with Button"})
            elif type == "animation":
                kwargs["animation_file_id"] = file_id
            elif type == "audio":
                kwargs.update({"document_file_id": file_id, "title": "Document with Button"})
            elif type == "document":
                kwargs.update({"document_file_id": file_id, "title": "Document with Button"})
            elif type == "sticker":
                kwargs["photo_file_id"] = file_id
            elif type == "voice":
                kwargs.update({"voice_file_id": file_id, "title": "Voice with Button"})

            result.append(result_class(**kwargs))
        else:
            result.append(
                InlineQueryResultArticle(
                    id=str(uuid4()),
                    title="AFK Inline!",
                    reply_markup=button,
                    input_message_content=InputTextMessageContent(
                        teks,
                        parse_mode=enums.ParseMode.HTML,
                    ),
                )
            )
        return result
    except Exception:
        raise


"""
Inline BMKG
"""


async def inline_bmkg(results, inline, langs):
    try:
        uniq = str(inline.query.split()[1])
        data_result = ctx.state.get(uniq, uniq)
        if not data_result:
            return results

        auto = data_result.get("auto", {}).get("Infogempa", {}).get("gempa", {})
        terkini = data_result.get("terkini", {}).get("Infogempa", {}).get("gempa", [])

        text = langs("inline_bmkg").format(
            auto.get("Tanggal", "-"),
            auto.get("Jam", "-"),
            auto.get("Wilayah", "-"),
            auto.get("Coordinates", "-"),
            auto.get("Magnitude", "-"),
            auto.get("Kedalaman", "-"),
            auto.get("Potensi", "-"),
            auto.get("Dirasakan", "-"),
        )
        per_page = 5
        page = 0
        sliced = terkini[page * per_page : (page + 1) * per_page]
        total_pages = (len(terkini) + per_page - 1) // per_page

        buttons = []
        for idx, item in enumerate(sliced):
            judul = f"{item['Tanggal']} {item['Magnitude']} M - {item['Wilayah'][:20]}"
            callback_data = f"nxtbmkg_{uniq}_{page * per_page + idx}"
            buttons.append([("⬇️ " + judul, callback_data)])

        nav_buttons = [(str(i + 1), f"viewgempa_{i}_{uniq}") for i in range(total_pages)]
        buttons.append(nav_buttons)

        results.append(
            InlineQueryResultArticle(
                id=str(uuid4()),
                title="🔴 Gempa Terkini (Auto)",
                description="Gempa terbaru dari BMKG dengan tombol navigasi.",
                input_message_content=InputTextMessageContent(
                    text,
                    disable_web_page_preview=True,
                ),
                reply_markup=ikb(buttons),
            )
        )

        return results

    except Exception:
        raise


"""
Inline Streaming
"""


async def inline_streaming(results, inline, langs):
    _, uniqs = inline.query.split()
    data_play = ctx.state.get(uniqs, uniqs)
    chat_id = int(data_play["chat_id"])
    user_id = int(data_play["clientid"])
    videoid = str(data_play["vidid"])
    queue = ctx.stream_manager.get_queue(chat_id, user_id)
    current_media = queue[0]
    mode = current_media["mode"]
    type_media = current_media["media_type"]
    media_link = current_media["url"]
    media_title = current_media["song_name"]
    title = f"<a href='{media_link}'>{media_title}</a>"
    singer = current_media["singer"]
    dur = current_media["dur"]
    durations = format_duration(int(dur))
    thumbnail = current_media["thumb"]
    sended = await ctx.bot.send_photo(LOG_BACKUP, thumbnail)
    key_user = f"{user_id}{chat_id}"
    data_fdelete = ctx.state.get(key_user, "streaming_inline_delete")
    logger.info(data_fdelete)
    if data_fdelete is not None:
        chatids = int(data_fdelete["chat_id"])
        msgid = int(data_fdelete["message_id"])
        durs = timedelta(seconds=dur)
        total_seconds = int(durs.total_seconds())

        client = ctx.session.get_session(user_id)
        await ctx.task_manager.create_task(
            auto_delete_message(client, chatids, msgid, delay=total_seconds), name=f"deleted_{msgid}"
        )
    users = data_play["request_by"]
    msg = langs("inline_streaming")["msg_stream"].format(mode, type_media, title, singer, durations, users)
    buttons = ikb(
        [
            [
                (langs("btn_addplaylist"), f"streaming_ctrl {uniqs} tolist:{videoid}"),
                (langs("btn_delplaylist"), f"streaming_ctrl {uniqs} delist:{videoid}"),
            ],
            [(langs("btn_ctrl_stream"), f"streaming_ctrl {uniqs} control")],
            [(langs("btn_close"), f"close inline_streaming {uniqs}")],
        ]
    )
    logger.info(f"Button: {buttons}")
    try:
        if sended:
            results.append(
                InlineQueryResultCachedPhoto(
                    photo_file_id=sended.photo.file_id,
                    title="Now Playing",
                    description=f"{media_title} - {singer}",
                    caption=msg,
                    reply_markup=buttons,
                )
            )
        else:
            results.append(
                InlineQueryResultArticle(
                    id=str(uuid4()),
                    title="Now Playing",
                    description=f"{media_title} - {singer}",
                    input_message_content=InputTextMessageContent(msg, disable_web_page_preview=True),
                    reply_markup=buttons,
                )
            )
        await ctx.task_manager.create_task(ctx.bot.delete_cache(sended), name=f"deleted_{sended.id}")
        return results
    except Exception:
        raise


"""
Inline PMPermit
"""


async def pmpermit_inline(result, inline_query, langs):
    try:
        client = inline_query.from_user.id
        uniq = str(inline_query.query.split()[1])
        him = int(inline_query.query.split()[2])
        get_id = ctx.state.get(uniq, f"idm_{him}")
        message = [obj for obj in get_objects() if id(obj) == get_id][0]
        gtext = await ctx.db.get_var(client, "PMTEXT")
        pm_text = gtext if gtext else langs("pmpermit_msg")
        pm_warns = await ctx.db.get_var(client, "PMLIMIT") or LIMIT
        Flood = ctx.state.get(client, him)
        teks, button = ButtonUtils.parse_msg_buttons(pm_text)
        button = await ButtonUtils.create_inline_keyboard(button, client)
        fsub = await ctx.db.get_var(client, "PMSUB")
        if fsub:
            userbot = ctx.session.get_session(client)
            require_join = False
            try:

                member = await userbot.get_chat_member(fsub, him)
                if member.status == enums.ChatMemberStatus.MEMBER:
                    try:
                        del flood[str(him)]
                        data_todelete = ctx.state.get(
                            f"pmpermit_inline {uniq} {him}",
                            f"pmpermit_inline {uniq} {him}",
                        )
                        chat_id = int(data_todelete.get("chat"))
                        msgid = int(data_todelete.get("_id"))
                        await userbot.delete_messages(chat_id, msgid)
                    except Exception:
                        pass
                    return await ctx.db.add_to_var(client, "PM_OKE", him)
            except UserNotParticipant:
                require_join = True
            except ChatAdminRequired:
                require_join = False

            if require_join:
                link = (await userbot.create_chat_invite_link(fsub)).invite_link
                def_button = ikb(
                    [
                        [(langs("pmpermit_button")["join_here"], link, "url")],
                        [(langs("pmpermit_button")["block_report"], f"pm_tools block {client} {him} {uniq}")],
                        [
                            (
                                langs("pmpermit_button")["warn"].format(Flood, pm_warns),
                                f"pm_tools warns {client} {him} {uniq}",
                            )
                        ],
                    ]
                )
            else:
                def_button = ikb(
                    [
                        [
                            (langs("pmpermit_button")["approve"], f"pm_tools approve {client} {him} {uniq}"),
                            (
                                langs("pmpermit_button")["disapprove"],
                                f"pm_tools disapprove {client} {him} {uniq}",
                            ),
                        ],
                        [(langs("pmpermit_button")["block_report"], f"pm_tools block {client} {him} {uniq}")],
                        [
                            (
                                langs("pmpermit_button")["warn"].format(Flood, pm_warns),
                                f"pm_tools warns {client} {him} {uniq}",
                            )
                        ],
                    ]
                )
        else:
            def_button = ikb(
                [
                    [
                        (langs("pmpermit_button")["approve"], f"pm_tools approve {client} {him} {uniq}"),
                        (langs("pmpermit_button")["disapprove"], f"pm_tools disapprove {client} {him} {uniq}"),
                    ],
                    [(langs("pmpermit_button")["block_report"], f"pm_tools block {client} {him} {uniq}")],
                    [
                        (
                            langs("pmpermit_button")["warn"].format(Flood, pm_warns),
                            f"pm_tools warns {client} {him} {uniq}",
                        )
                    ],
                ]
            )
        if button:
            for row in def_button.inline_keyboard:
                button.inline_keyboard.append(row)
        else:
            button = def_button
        tekss = await Tools.escape_filter(message, teks, Tools.parse_words, target_chat_id=him)
        media = await ctx.db.get_var(client, "PMMEDIA")
        if media:
            file_id = str(media["file_id"])
            type = str(media["type"])
            type_mapping = {
                "photo": InlineQueryResultCachedPhoto,
                "video": InlineQueryResultCachedVideo,
                "animation": InlineQueryResultCachedAnimation,
                "audio": InlineQueryResultCachedDocument,
                "document": InlineQueryResultCachedDocument,
                "sticker": InlineQueryResultCachedDocument,
                "voice": InlineQueryResultCachedVoice,
            }
            result_class = type_mapping[type]
            kwargs = {
                "id": str(uuid4()),
                "reply_markup": button,
            }
            if type == "photo":
                kwargs["caption"] = tekss
                kwargs["photo_file_id"] = file_id
            elif type == "video":
                kwargs["caption"] = tekss
                kwargs["video_file_id"] = file_id
                kwargs["title"] = "Video with Button"
            elif type == "animation":
                kwargs["caption"] = tekss
                kwargs["animation_file_id"] = file_id
            elif type in ["audio", "document"]:
                kwargs["caption"] = tekss
                kwargs["document_file_id"] = file_id
                kwargs["title"] = f"{type.capitalize()} with Button"
            elif type == "sticker":
                kwargs["caption"] = tekss
                kwargs["document_file_id"] = file_id
                kwargs["title"] = f"{type.capitalize()} with Button"
            elif type == "voice":
                kwargs["caption"] = tekss
                kwargs["voice_file_id"] = file_id
                kwargs["title"] = "Voice with Button"

            result_obj = result_class(**kwargs)
            result.append(result_obj)
        else:
            result.append(
                InlineQueryResultArticle(
                    id=str(uuid4()),
                    title="PMPermit NOn-Media",
                    input_message_content=InputTextMessageContent(
                        tekss,
                        disable_web_page_preview=True,
                    ),
                    reply_markup=button,
                )
            )
        return result
    except Exception:
        raise
    except VoiceMessagesForbidden:
        result.append(
            InlineQueryResultArticle(
                id=str(uuid4()),
                title="PMPermit NOn-Media",
                input_message_content=InputTextMessageContent(
                    tekss,
                    disable_web_page_preview=True,
                ),
                reply_markup=button,
            )
        )
        return result


"""
Error Fallback Search
"""


async def _error_fallback(answers, text, langs):
    msg = langs("inline_error_fallback")["msg"]
    buttons = ikb([[(langs("btn_close"), "buttonclose")]])
    answers.append(
        InlineQueryResultArticle(
            id=str(uuid4()),
            title=langs("inline_error_fallback")["title"].format(text),
            description=msg,
            input_message_content=InputTextMessageContent(
                msg,
                disable_web_page_preview=False,
            ),
            reply_markup=buttons,
        )
    )


"""
Inline Youtube
"""


async def inline_youtube_search(answers, text, langs):

    yt_search = await ctx.downloader_manager.search_youtube(text, limit=100)

    if not yt_search:
        answers.append(
            InlineQueryResultArticle(
                title="❌ No results found",
                description="Try different keywords",
                input_message_content=InputTextMessageContent(f"No YouTube results for: {text}"),
                thumb_url=URL_LOGO,
            )
        )
        return answers

    for i, video in enumerate(yt_search[:50]):
        video_data = {
            "id": video.id,
            "title": video.title,
            "channel": video.channel,
            "duration": video.duration,
            "views": video.view_count or 0,
            "url": video.url,
            "query": text,
            "index": i,
        }
        video_id_str = str(uuid4())[:8]
        ctx.state.set(video_id_str, video_id_str, video_data)

        title = video.title[:40] + "..." if len(video.title) > 40 else video.title
        description = f"{video.channel} • {format_duration(video.duration)}"
        text_btn = langs("cbproses_msg").format(ctx.bot.proses)
        answers.append(
            InlineQueryResultArticle(
                id=video_id_str,
                title=f"🎬 {title}",
                description=description,
                input_message_content=InputTextMessageContent(f"🎬 Loading YouTube: {video.title}"),
                thumb_url=f"https://i.ytimg.com/vi/{video.id}/hqdefault.jpg",
                reply_markup=ikb([[(text_btn, "noop")]]),
            )
        )

    return answers


"""
Inline Google
"""


async def google_search_func(results, text, langs):
    encoded_text = HTML.clean_text(text)
    web_search = WebSearch()
    search_results = await web_search.query(encoded_text, num_results=10)
    if "Failed to fetch search results" in search_results:
        return await _error_fallback(results, text, langs)

    for result in search_results:
        link = result.url
        title = result.title
        snippet = result.snippet
        if not link.startswith("http"):
            valid_link = f"https:{link}"
        else:
            valid_link = link
        # print(valid_link)

        message_text = f"<a href='{valid_link}'>{html.escape(title)}</a>\n"
        message_text += langs("inline_google_search")["msg"].format(html.escape(snippet), ctx.bot.me.username)

        results.append(
            InlineQueryResultArticle(
                id=str(uuid4()),
                title=title,
                input_message_content=InputTextMessageContent(
                    message_text,
                    parse_mode=enums.ParseMode.HTML,
                    disable_web_page_preview=True,
                ),
                url=valid_link,
                description=snippet,
                thumb_url="https://te.legra.ph/file/ed8ea62ae636793000bb4.jpg",
                reply_markup=ikb(
                    [
                        [(langs("inline_google_search")["btn_url"], valid_link, "url")],
                        [
                            (
                                langs("btn_search_inline"),
                                f"google {text}",
                                "switch_inline_query_current_chat",
                            )
                        ],
                    ]
                ),
            )
        )

    return results


"""
Inline LK21
"""


async def lk21_search_func_v2(results, text, langs):
    try:
        encoded_text = HTML.clean_text(text)
        url = f"https://yasirapi.eu.org/lk21?q={encoded_text}&page=1&domain=tv6.lk21official.cc"

        response = await Tools.fetch.get(url)
        data_result = response.json()

        if data_result.get("status_code") != 200:
            return await _error_fallback(results, text, langs)

        search_results = data_result.get("result", [])

        for item in search_results[:50]:
            judul = item.get("judul", "No Title")
            link = item.get("link", "#")
            kategori = item.get("kategori", "N/A")
            dl_link = item.get("dl", "#")
            year_match = re.search(r"\((\d{4})\)", judul)
            year = year_match.group(1) if year_match else "N/A"

            clean_title = re.sub(r"\s*\(\d{4}\)", "", judul)
            clean_title = clean_title.replace(" - Series", "")

            is_series = "Series" in judul
            item_type = langs("inline_lk21")["tv_series"] if is_series else langs("inline_lk21")["movie"]
            emoji = "📺" if is_series else "🎬"

            message_text = langs("inline_lk21")["msg_result"].format(
                html.escape(clean_title), emoji, item_type, year, kategori, link, dl_link, ctx.bot.me.username
            )

            buttons = [
                [
                    (langs("inline_lk21")["btn_view"], link, "url"),
                    (langs("inline_lk21")["btn_dl"], dl_link, "url"),
                ]
            ]
            buttons.append(
                [
                    (
                        langs("btn_search_inline"),
                        f"lk21 {text}",
                        "switch_inline_query_current_chat",
                    )
                ]
            )

            results.append(
                InlineQueryResultArticle(
                    id=str(uuid4()),
                    title=f"{emoji} {clean_title}",
                    description=f"{item_type} • {year} • {kategori}",
                    input_message_content=InputTextMessageContent(
                        message_text=message_text,
                        parse_mode=enums.ParseMode.HTML,
                        disable_web_page_preview=False,
                    ),
                    thumb_url="https://te.legra.ph/file/ed8ea62ae636793000bb4.jpg",
                    reply_markup=ikb(buttons),
                )
            )

        return results

    except Exception:
        raise


"""
Inline Tiktok
"""


async def titok_search_func(results, query, langs):
    try:
        encoded_query = HTML.clean_text(query)
        url = f"https://api.botcahx.eu.org/api/search/tiktoks?query={encoded_query}&apikey={API_BOTCAHX}"

        response = await Tools.fetch.get(url)
        data_result = response.json()

        if not data_result.get("status"):
            return await _error_fallback(results, encoded_query, langs)

        search_results = data_result.get("result", {}).get("data", [])

        for item in search_results[:50]:
            video_id = item.get("video_id", "N/A")
            title = item.get("title", "No Title")
            duration = item.get("duration", 0)
            play_url = item.get("play", "#")
            wmplay_url = item.get("wmplay", "#")
            cover_url = item.get("cover", "")

            author = item.get("author", {})
            author_name = author.get("nickname", "Unknown")
            author_username = author.get("unique_id", "unknown")

            play_count = item.get("play_count", 0)
            digg_count = item.get("digg_count", 0)
            comment_count = item.get("comment_count", 0)
            share_count = item.get("share_count", 0)

            music_info = item.get("music_info", {})
            music_title = music_info.get("title", "Original Sound")
            music_author = music_info.get("author", "Unknown")

            clean_title = title[:100] + "..." if len(title) > 100 else title
            formatted_duration = format_duration(duration)
            description = (
                f"{author_name} • {formatted_duration} • "
                f"👁️ {format_views(play_count)} • ❤️ {format_views(digg_count)}"
            )

            caption = langs("inline_tiktok_search")["msg_result"].format(
                html.escape(clean_title),
                html.escape(author_name),
                author_username,
                formatted_duration,
                format_views(play_count),
                format_views(digg_count),
                format_views(comment_count),
                format_views(share_count),
                html.escape(music_title),
                html.escape(music_author),
                ctx.bot.me.username,
            )
            buttons = [
                [
                    (langs("inline_tiktok_search")["btn_no_wm"], play_url, "url"),
                    (langs("inline_tiktok_search")["btn_wm"], wmplay_url, "url"),
                ]
            ]

            music_url = item.get("music", "")
            if music_url and music_url != "#":
                buttons.append([(langs("inline_yt_search")["btn_dl_aud"], music_url, "url")])

            buttons.append(
                [
                    (
                        langs("btn_search_inline"),
                        f"tiktok {query}",
                        "switch_inline_query_current_chat",
                    )
                ]
            )

            results.append(
                InlineQueryResultVideo(
                    id=video_id,
                    title=clean_title,
                    description=description,
                    video_url=play_url,
                    thumb_url=cover_url,
                    mime_type="video/mp4",
                    video_duration=duration,
                    caption=caption,
                    parse_mode=enums.ParseMode.HTML,
                    reply_markup=ikb(buttons),
                )
            )

        return results

    except Exception:
        raise


"""
Inline Pinterest Search
"""


async def pinterest_search_func(results, query, langs):
    try:
        encoded_query = HTML.clean_text(query)
        data_json = {"query": encoded_query, "type": ""}
        url = "https://api.siputzx.my.id/api/s/pinterest"
        response = await Tools.fetch.post(url, json=data_json)

        if response.status_code != 200:
            return await _error_fallback(results, encoded_query, langs)

        data_result = response.json()

        if not data_result.get("status") or not data_result.get("data"):
            return await _error_fallback(results, encoded_query, langs)

        search_results = data_result.get("data", [])

        for item in search_results[:50]:
            pin_id = item.get("id", "N/A")
            pin_url = item.get("pin", "#")
            image_url = item.get("image_url", "")
            video_url = item.get("video_url", "")
            gif_url = item.get("gif_url", "")
            content_type = item.get("type", "image")

            grid_title = item.get("grid_title", "")
            description = item.get("description", "No description")

            pinner = item.get("pinner", {})
            pinner_name = pinner.get("full_name", "Unknown")
            pinner_username = pinner.get("username", "unknown")
            pinner_followers = pinner.get("follower_count", 0)

            board = item.get("board", {})
            board_name = board.get("name", "Unknown Board")
            board_pin_count = board.get("pin_count", 0)

            reaction_counts = item.get("reaction_counts", {})
            total_reactions = sum(reaction_counts.values()) if reaction_counts else 0
            created_at = item.get("created_at", "Unknown date")

            clean_title = description[:100] + "..." if len(description) > 100 else description
            if not clean_title.strip():
                clean_title = grid_title[:100] + "..." if grid_title else "Pinterest Pin"

            caption = langs("inline_pin_search")["msg_result"].format(
                html.escape(clean_title),
                html.escape(pinner_name),
                pinner_username,
                format_views(pinner_followers),
                html.escape(board_name),
                format_views(board_pin_count),
                format_views(total_reactions),
                created_at,
                content_type.title(),
            )
            if description.strip() and description != " ":
                caption += langs("inline_pin_search")["desc"].format(html.escape(description[:200]))
                if len(description) > 200:
                    caption += "..."
                caption += "\n\n"

            caption += f"\n<i>@{ctx.bot.me.username}</i></blockquote>"

            buttons = [
                [
                    (langs("inline_pin_search")["btn_viewpin"], pin_url, "url"),
                    (langs("inline_pin_search")["btn_pinner"], f"https://pinterest.com/{pinner_username}", "url"),
                ]
            ]

            board_url = board.get("url", "")
            if board_url:
                buttons.append(
                    [(langs("inline_pin_search")["btn_viewboard"], f"https://pinterest.com{board_url}", "url")]
                )

            buttons.append(
                [
                    (
                        langs("btn_search_inline"),
                        f"pinterest {query}",
                        "switch_inline_query_current_chat",
                    )
                ]
            )

            if content_type == "video" and video_url:
                results.append(
                    InlineQueryResultVideo(
                        id=pin_id,
                        title=clean_title,
                        description=f"{pinner_name} • {content_type} • ❤️ {format_views(total_reactions)}",
                        video_url=video_url,
                        thumb_url=image_url,
                        mime_type="video/mp4",
                        caption=caption,
                        parse_mode=enums.ParseMode.HTML,
                        reply_markup=ikb(buttons),
                    )
                )
            elif gif_url:
                results.append(
                    InlineQueryResultVideo(
                        id=pin_id,
                        title=clean_title,
                        description=f"{pinner_name} • GIF • ❤️ {format_views(total_reactions)}",
                        video_url=gif_url,
                        thumb_url=image_url,
                        mime_type="video/mp4",  # Telegram handles GIFs as videos
                        caption=caption,
                        parse_mode=enums.ParseMode.HTML,
                        reply_markup=ikb(buttons),
                    )
                )
            else:
                results.append(
                    InlineQueryResultPhoto(
                        id=pin_id,
                        title=clean_title,
                        description=f"{pinner_name} • {content_type} • ❤️ {format_views(total_reactions)}",
                        photo_url=image_url,
                        thumb_url=image_url,
                        caption=caption,
                        parse_mode=enums.ParseMode.HTML,
                        reply_markup=ikb(buttons),
                    )
                )

        return results

    except Exception:
        raise
        # return await _error_fallback(results, encoded_query, langs)


"""
Inline Spotify Search
"""


async def spotify_search_func(results, query, langs):
    try:
        encoded_query = HTML.clean_text(query)
        main_url = f"https://api.siputzx.my.id/api/s/spotify?query={encoded_query}"
        fallback_url = f"https://api.botcahx.eu.org/api/search/spotify?query={encoded_query}&apikey={API_BOTCAHX}"

        response = None
        data_result = None
        source = "main"

        try:
            response = await Tools.fetch.get(main_url)
            if response.status_code == 200:
                data_result = response.json()
                if data_result.get("status") and data_result.get("data"):
                    source = "main"
                else:
                    return await _error_fallback(results, encoded_query, langs)
            else:
                return await _error_fallback(results, encoded_query, langs)
        except Exception as e:
            print(f"Main API failed: {e}, trying fallback...")
            try:
                response = await Tools.fetch.get(fallback_url)
                if response.status_code == 200:
                    data_result = response.json()
                    if data_result.get("status") and data_result.get("result", {}).get("data"):
                        source = "fallback"
                    else:
                        return await _error_fallback(results, encoded_query, langs)
                else:
                    return await _error_fallback(results, encoded_query, langs)
            except Exception:
                return await _error_fallback(results, encoded_query, langs)

        if not data_result:
            return await _error_fallback(results, encoded_query, langs)

        if source == "main":
            search_results = data_result.get("data", [])
        else:  # fallback
            search_results = data_result.get("result", {}).get("data", [])

        if not search_results:
            return await _error_fallback(results, encoded_query, langs)

        for item in search_results[:50]:
            if source == "main":
                track_url = item.get("track_url", "#")
                track_id = track_url.split("/")[-1]
                thumbnail = item.get("thumbnail", "")
                title = item.get("title", "No Title")
                artist = item.get("artist", "Unknown Artist")
                duration = item.get("duration", "0:00")
                preview_url = item.get("preview_url", "No preview available")
                album = item.get("album", "Unknown Album")
                release_date = item.get("release_date", "Unknown")

                clean_title = html.escape(title[:80] + "..." if len(title) > 80 else title)
                clean_artist = html.escape(artist)
                clean_album = html.escape(album)

                caption = langs("inline_spot_search")["msg_result"].format(
                    clean_title, clean_artist, clean_album, duration, release_date
                )

                if preview_url and preview_url != "No preview available":
                    caption += langs("inline_spot_search")["preview_avail"]
                else:
                    caption += langs("inline_spot_search")["preview_notavail"]

                caption += f"\n<i>@{ctx.bot.me.username}</i></blockquote>"

            else:
                track_url = item.get("url", "#")
                track_id = track_url.split("/")[-1]
                title = item.get("title", "No Title")
                duration = item.get("duration", "0:00")
                popularity = item.get("popularity", "0%")
                preview_url = item.get("preview", None)

                title_parts = title.split(" - ", 1)
                if len(title_parts) == 2:
                    artist_name = title_parts[0]
                    track_title = title_parts[1]
                else:
                    artist_name = "Unknown Artist"
                    track_title = title

                clean_title = html.escape(track_title[:80] + "..." if len(track_title) > 80 else track_title)
                clean_artist = html.escape(artist_name)

                caption = langs("inline_spot_search")["msg_result2"].format(
                    clean_title, clean_artist, duration, popularity
                )

                if preview_url:
                    caption += langs("inline_spot_search")["preview_avail"]
                else:
                    caption += langs("inline_spot_search")["preview_notavail"]

                caption += f"\n<i>@{ctx.bot.me.username}</i></blockquote>"

            buttons = [
                [
                    (langs("inline_yt_search")["btn_dl_aud"], f"spot_audio_{track_id}"),
                ]
            ]

            if preview_url and preview_url != "No preview available" and preview_url:
                buttons[0].append((langs("btn_preview_aud"), preview_url, "url"))

            buttons.append(
                [
                    (
                        langs("btn_search_inline"),
                        f"spotify {query}",
                        "switch_inline_query_current_chat",
                    )
                ]
            )

            description = f"{clean_artist} • {duration}"
            if source == "fallback":
                description += f" • {popularity}"

            thumb_url = (
                thumbnail
                if source == "main"
                else "https://storage.googleapis.com/pr-newsroom-wp/1/2023/05/Spotify_Primary_Logo_RGB_Green.png"
            )

            results.append(
                InlineQueryResultArticle(
                    id=str(uuid4()),
                    title=f"🎵 {clean_title}",
                    description=description,
                    input_message_content=InputTextMessageContent(
                        message_text=caption,
                        parse_mode=enums.ParseMode.HTML,
                        disable_web_page_preview=False,
                    ),
                    thumb_url=thumb_url,
                    reply_markup=ikb(buttons),
                )
            )

        return results

    except Exception:
        raise


"""
Inline Broadcast
"""


async def inline_broadcast(results, inline_query, langs):
    uniq = str(inline_query.query.split()[1])
    _data_inline = ctx.state.get(uniq, "inline_broadcast")
    if not _data_inline:
        return
    _text = _data_inline["text"]
    _buttons = _data_inline["buttons"]
    _file_id = _data_inline["file_id"]
    _type = _data_inline["type"]
    if _type != "text":
        type_mapping = {
            "photo": InlineQueryResultCachedPhoto,
            "video": InlineQueryResultCachedVideo,
            "animation": InlineQueryResultCachedAnimation,
            "audio": InlineQueryResultCachedDocument,
            "document": InlineQueryResultCachedDocument,
            "sticker": InlineQueryResultCachedPhoto,
            "voice": InlineQueryResultCachedVoice,
        }
        result_class = type_mapping[_type]
        kwargs = {
            "caption": _text,
            "reply_markup": _buttons,
        }
        if _type == "photo":
            kwargs["photo_file_id"] = _file_id
        elif _type == "video":
            kwargs.update({"video_file_id": _file_id, "title": "Video with Button"})
        elif _type == "animation":
            kwargs["animation_file_id"] = _file_id
        elif _type == "audio":
            kwargs.update({"document_file_id": _file_id, "title": "Document with Button"})
        elif _type == "document":
            kwargs.update({"document_file_id": _file_id, "title": "Document with Button"})
        elif _type == "sticker":
            kwargs["photo_file_id"] = _file_id
        elif _type == "voice":
            kwargs.update({"voice_file_id": _file_id, "title": "Voice with Button"})

        results.append(result_class(**kwargs))
    else:
        results.append(
            InlineQueryResultArticle(
                id=str(uuid4()),
                title="Inline Broadcast!",
                reply_markup=_buttons,
                input_message_content=InputTextMessageContent(
                    _text,
                ),
            )
        )
    return results


"""
Inline Player
"""


async def inline_media_player(answer, inline_query, langs):
    try:
        _, uniq = inline_query.query.split()
        user_id = inline_query.from_user.id
        if uniq.startswith("playlist_"):
            data_player = await ctx.db.get_var(user_id, "my_playlist")
            results = await ctx.downloader_manager.search_youtube(data_player[0], limit=10)
            yt_search = results[0]
            title = yt_search.title
            thumbs = f"https://i.ytimg.com/vi/{yt_search.id}/hqdefault.jpg"
            duration = format_duration(yt_search.duration)
            msg = langs("inline_player")["msg_playlist"].format(title, duration, len(data_player))
            buttons = ikb(
                [
                    [
                        (langs("btn_play_audio"), f"msplay audio {uniq}"),
                        (langs("btn_play_video"), f"msplay video {uniq}"),
                    ],
                    [
                        (langs("btn_close"), f"close inline_player {uniq}"),
                    ],
                ]
            )
        else:
            data_player = ctx.state.get(uniq, uniq)
            query_text = str(data_player["title"])
            results = await ctx.downloader_manager.search_youtube(query_text, limit=10)
            ctx.state.set(uniq, "search_player_results", results)
            ctx.state.set(uniq, "current_index", 0)
            yt_search = results[0]
            title = yt_search.title
            thumbs = f"https://i.ytimg.com/vi/{yt_search.id}/hqdefault.jpg"
            duration = format_duration(yt_search.duration)
            msg = langs("inline_player")["msg_play"].format(title, duration, len(results))
            buttons = ikb(
                [
                    [
                        (langs("btn_play_audio"), f"msplay audio {uniq}"),
                        (langs("btn_play_video"), f"msplay video {uniq}"),
                    ],
                    [
                        (langs("btn_play_prev"), f"msplay prev {uniq}"),
                        (langs("btn_close"), f"close inline_player {uniq}"),
                        (langs("btn_play_next"), f"msplay next {uniq}"),
                    ],
                ]
            )
        answer.append(
            InlineQueryResultPhoto(
                photo_url=thumbs,
                caption=msg,
                title=title,
                reply_markup=buttons,
            )
        )
        return answer
    except Exception:
        raise


"""
Inline SetLang Userbot
"""


async def inline_setublang(answer, inline_query, langs):
    user_id = inline_query.from_user.id
    available_langs = ctx.bot._languages
    user_lang = ctx.bot._client_langs.get(user_id, "gaul")
    keyboard = []
    row = []
    for i in available_langs:
        row.append((available_langs[i]["name"], f"ubstlg inline_stublang {i}"))
        if len(row) == 2:
            keyboard.append(row)
            row = []

    if row:
        keyboard.append(row)
    keyboard.append([(langs("btn_close"), "close inline_stublang")])
    buttons = ikb(keyboard)
    bahasa = available_langs[user_lang]["name"]
    msg = langs("current_langs").format(ctx.bot.sukses, bahasa)
    answer.append(
        InlineQueryResultArticle(
            id=str(uuid4()),
            title="Userbot Setlang",
            reply_markup=buttons,
            input_message_content=InputTextMessageContent(
                msg,
            ),
        )
    )
    return answer
