import asyncio
import os
import re
import traceback
from datetime import datetime, timedelta
from gc import get_objects
from html import escape

import requests
from pyrogram import enums, filters, raw
from pyrogram.errors import (
    FloodPremiumWait,
    FloodWait,
    ListenerTimeout,
    MediaCaptionTooLong,
    MessageNotModified,
    WebpageMediaEmpty,
)
from pyrogram.helpers import ikb, kb
from pyrogram.raw.types import InputGroupCall
from pyrogram.types import (
    InputMediaAnimation,
    InputMediaAudio,
    InputMediaDocument,
    InputMediaPhoto,
    InputMediaVideo,
)

from src.config import (
    API_BOTCAHX,
    API_MAELYN,
    BOT_NAME,
    DEFAULT_PREFIXES,
    HELPABLE,
    KYNAN,
    LOG_BACKUP,
    LOG_SELLER,
    SUDO_OWNERS,
    URL_LOGO,
    USENAME_OWNER,
    WaktuJakarta,
    ctx,
    ubot_prefixes,
)
from src.helpers import (
    HTML,
    ButtonUtils,
    MessageHelpers,
    TelegramProgressBar,
    Tools,
    auto_delete_message,
    format_views,
    gen_qthumb,
    gens_font,
    paginate_categories,
    paginate_modules,
    process_queue_thumbnail,
    query_fonts,
    unpackInlineMessage,
)
from src.logs import logger

from .pmpermit_command import LIMIT, flood
from .streaming_command import skip_songs

CONVERSATIONS = {}


async def settings_language(client, message, langs):
    user_id = message.from_user.id
    _langs = [client._languages[i]["name"] for i in client._languages]
    rows = [_langs[i : i + 3] for i in range(0, len(_langs), 3)]
    keyboard = kb(
        rows,
        resize_keyboard=True,
        one_time_keyboard=True,
    )
    user_lang = client._client_langs.get(user_id)
    if user_lang is None:
        client._client_langs[user_id] = "gaul"
        await ctx.db.set_var(user_id, "self_langs", "gaul")
    try:
        bahasa = client._languages[user_lang]["name"]
    except KeyError:
        bahasa = client._languages["gaul"]["name"]
    msg = langs("current_langs").format(client.sukses, bahasa)
    return await message.reply(msg, reply_markup=keyboard)


async def user_set_langs(client, message, langs):
    user_id = message.from_user.id
    selected = message.text

    lang_code = next((code for code, data in client._languages.items() if data.get("name") == selected), None)
    if not lang_code:
        return
    client._client_langs[user_id] = lang_code
    await ctx.db.set_var(user_id, "self_langs", lang_code)
    buttons = ButtonUtils.start_menu(user_id, langs)
    return await message.reply(langs("user_set_langs").format(client.sukses, selected), reply_markup=buttons)


async def cbubstlang(client, callback, langs):
    _, uniq, code_name = callback.data.split()
    user_id = callback.from_user.id
    data = ctx.state.get(uniq, uniq)
    if not data:
        return await callback.answer(langs("cbdata_not_found").format(client.gagal), True)
    client_id = int(data["me"])
    sudo_users = await ctx.db.get_list_from_var(client_id, "SUDOERS")
    if user_id not in sudo_users and user_id != client_id:
        return await callback.answer(langs("dont_click_not_member").format(client.me.username), True)
    bahasa = client._languages[code_name]["name"]
    client._client_langs[user_id] = code_name
    await ctx.db.set_var(user_id, "self_langs", code_name)
    buttons = ikb([[(langs("btn_close"), f"close {uniq}")]])
    return await callback.edit_message_text(langs("user_set_langs").format(client.sukses, bahasa), reply_markup=buttons)


async def cb_help(client, callback_query, langs):
    await callback_query.answer()
    user_id = callback_query.from_user.id
    lang = client._client_langs.get(user_id, "gaul")
    mod_match = re.match(r"help_module\((.+?),(.+?),(.+?)\)", callback_query.data)
    category_match = re.match(r"help_category\((.+?),(.+?)\)", callback_query.data)
    catprev_match = re.match(r"help_catprev\((.+?)\)", callback_query.data)
    catnext_match = re.match(r"help_catnext\((.+?)\)", callback_query.data)
    backcat_match = re.match(r"help_backcat\((.+?)\)", callback_query.data)
    back_module_match = re.match(r"help_back_module\((.+?),(.+?)\)", callback_query.data)
    prev_match = re.match(r"help_prev\((.+?),(.+?)\)", callback_query.data)
    next_match = re.match(r"help_next\((.+?),(.+?)\)", callback_query.data)
    back_match = re.match(r"help_back\((\d+)\)", callback_query.data)
    create_match = re.match(r"help_create", callback_query.data)
    is_bot = await ctx.db.get_var(user_id, "is_bot")
    is_bot_pro = await ctx.db.get_var(user_id, "is_bot_pro")
    is_bot_basic = await ctx.db.get_var(user_id, "is_bot_basic")
    if is_bot:
        if is_bot_pro:
            visible_helpable = HELPABLE
            plan_teks = langs("plan_pro")
        elif is_bot_basic:
            visible_helpable = {name: data for name, data in HELPABLE.items() if not data.get("is_pro", False)}
            plan_teks = langs("plan_basic")
        else:
            visible_helpable = {
                name: data
                for name, data in HELPABLE.items()
                if not data.get("is_pro", False) and not data.get("is_basic", False)
            }
            plan_teks = langs("plan_lite")
    else:
        plan = await ctx.db.get_var(user_id, "plan") or "lite"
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
    prefix = ubot_prefixes.get(user_id, DEFAULT_PREFIXES)
    x_ = next(iter(prefix))
    full = f"<a href=tg://user?id={callback_query.from_user.id}>{callback_query.from_user.first_name} {callback_query.from_user.last_name or ''}</a>"
    cekpic = await ctx.db.get_var(user_id, "HELP_LOGO")
    text_help = await ctx.db.get_var(user_id, "text_help") or f"<b>🤖 {BOT_NAME} - {USENAME_OWNER}</b>"
    text_help2 = f"<blockquote><b>🤖 {BOT_NAME} - {USENAME_OWNER}</b></blockquote>"
    costum_cq = callback_query.edit_message_caption if cekpic else callback_query.edit_message_text
    total_categories = len(
        set([data["strings"][lang].get("category", "Uncategorized") for data in visible_helpable.values()])
    )
    costum_text = "caption" if cekpic else "text"
    headers_text = langs("plan_help").format(
        full,
        plan_teks,
        " ".join(prefix),
        len(visible_helpable),
        total_categories,
        text_help,
    )
    if mod_match:
        module = mod_match.group(1)
        prev_page_num = int(mod_match.group(2))
        category = mod_match.group(3)
        module_id = client.get_module_id_from_name(module, lang)
        module_data = visible_helpable[module_id]
        module_strings = module_data.get("strings", {}).get(lang) or module_data.get("strings", {}).get("gaul", {})
        module_help = module_strings.get("help", "No help available.")
        ctx.state.set(user_id, "prev_page_num", prev_page_num)
        if category != "all":
            ctx.state.set(user_id, "current_category", category)
        bot_text = module_help.format(x_, text_help2)
        if module_id == "markdown":
            try:
                button_ = ikb(
                    [
                        [
                            (langs("btn_formatting"), "markdown_format"),
                            (langs("btn_fillings"), "markdown_fillings"),
                        ],
                        [
                            (
                                langs("btn_back"),
                                f"help_back_module({prev_page_num},{category})",
                            ),
                        ],
                    ]
                )
                return await costum_cq(
                    **{costum_text: langs("text_markdown")},
                    reply_markup=button_,
                )
            except (FloodWait, FloodPremiumWait) as e:
                return await callback_query.answer(langs("cbfloodwait").format(client.gagal, e.value), True)
            except MessageNotModified:
                pass
            except MediaCaptionTooLong:
                return await callback_query.answer(langs("cbmediacaption_tolong"), True)
        elif module_id == "inline":
            inline_text = visible_helpable[module_id]["strings"][lang]["help"].format(client.me.username, text_help2)
            try:
                button = ikb(
                    [
                        [
                            (
                                langs("btn_back"),
                                f"help_back_module({prev_page_num},{category})",
                            ),
                        ]
                    ]
                )
                return await costum_cq(
                    **{costum_text: inline_text},
                    reply_markup=button,
                )
            except (FloodWait, FloodPremiumWait) as e:
                return await callback_query.answer(langs("cbfloodwait").format(client.gagal, e.value), True)

            except MessageNotModified:
                pass
            except MediaCaptionTooLong:
                return await callback_query.answer(langs("cbmediacaption_tolong"), True)
        else:
            try:
                button = ikb(
                    [
                        [
                            (
                                langs("btn_back"),
                                f"help_back_module({prev_page_num},{category})",
                            ),
                        ]
                    ]
                )
                return await costum_cq(
                    **{costum_text: bot_text},
                    reply_markup=button,
                )
            except (FloodWait, FloodPremiumWait) as e:
                return await callback_query.answer(langs("cbfloodwait").format(client.gagal, e.value), True)

            except MessageNotModified:
                pass
            except MediaCaptionTooLong:
                return await callback_query.answer(langs("cbmediacaption_tolong"), True)

    elif category_match:
        category = category_match.group(1)
        page_num = int(category_match.group(2))
        filtered_helpable = {
            name: data for name, data in visible_helpable.items() if data["strings"][lang]["category"] == category
        }
        sub_category_text = langs("category_text").format(
            category,
            full,
            plan_teks,
            " ".join(prefix),
            len(filtered_helpable),
            text_help,
        )

        ctx.state.set(user_id, "current_category", category)
        try:
            return await costum_cq(
                **{
                    costum_text: sub_category_text,
                },
                reply_markup=ikb(
                    paginate_modules(
                        page_num,
                        filtered_helpable,
                        "help",
                        category,
                        lang,
                        langs,
                    )
                ),
            )
        except MessageNotModified:
            pass

    elif catprev_match:
        curr_page = int(catprev_match.group(1))
        new_page = curr_page - 1
        try:
            return await costum_cq(
                **{
                    costum_text: headers_text,
                },
                reply_markup=ikb(paginate_categories(new_page, visible_helpable, "help", lang)),
            )
        except MessageNotModified:
            pass

    elif catnext_match:
        curr_page = int(catnext_match.group(1))
        new_page = curr_page + 1
        try:
            return await costum_cq(
                **{
                    costum_text: headers_text,
                },
                reply_markup=ikb(paginate_categories(new_page, visible_helpable, "help", lang)),
            )
        except MessageNotModified:
            pass

    elif backcat_match:
        page_num = int(backcat_match.group(1))
        ctx.state.delete(user_id, "current_category")
        try:
            return await costum_cq(
                **{
                    costum_text: headers_text,
                },
                reply_markup=ikb(paginate_categories(page_num, visible_helpable, "help", lang)),
            )
        except MessageNotModified:
            pass

    elif prev_match:
        curr_page = int(prev_match.group(1))
        category = prev_match.group(2)

        if category != "all":
            filtered_helpable = {
                name: data for name, data in visible_helpable.items() if data["strings"][lang]["category"] == category
            }
        else:
            filtered_helpable = visible_helpable
        sub_category_text = langs("category_text").format(
            category,
            full,
            plan_teks,
            " ".join(prefix),
            len(filtered_helpable),
            text_help,
        )
        try:
            return await costum_cq(
                **{costum_text: sub_category_text},
                reply_markup=ikb(
                    paginate_modules(
                        curr_page,
                        filtered_helpable,
                        "help",
                        category,
                        lang,
                        langs,
                    )
                ),
            )
        except (FloodWait, FloodPremiumWait) as e:
            return await callback_query.answer(langs("cbfloodwait").format(client.gagal, e.value), True)
        except MessageNotModified:
            pass

    elif next_match:
        next_page = int(next_match.group(1))
        category = next_match.group(2)

        if category != "all":
            filtered_helpable = {
                name: data for name, data in visible_helpable.items() if data["strings"][lang]["category"] == category
            }
        else:
            filtered_helpable = visible_helpable
        sub_category_text = langs("category_text").format(
            category,
            full,
            plan_teks,
            " ".join(prefix),
            len(filtered_helpable),
            text_help,
        )
        try:
            return await costum_cq(
                **{costum_text: sub_category_text},
                reply_markup=ikb(
                    paginate_modules(
                        next_page,
                        filtered_helpable,
                        "help",
                        category,
                        lang,
                        langs,
                    )
                ),
            )
        except (FloodWait, FloodPremiumWait) as e:
            return await callback_query.answer(langs("cbfloodwait").format(client.gagal, e.value), True)
        except MessageNotModified:
            pass
    elif back_match:
        prev_page_num = int(back_match.group(1))
        try:
            return await costum_cq(
                **{costum_text: headers_text},
                reply_markup=ikb(
                    paginate_modules(
                        prev_page_num,
                        visible_helpable,
                        "help",
                        category,
                        lang,
                        langs,
                    )
                ),
            )
        except (FloodWait, FloodPremiumWait) as e:
            return await callback_query.answer(langs("cbfloodwait").format(client.gagal, e.value), True)

        except MessageNotModified:
            pass
    elif create_match:
        try:
            return await costum_cq(
                **{
                    costum_text: headers_text,
                },
                reply_markup=ikb(paginate_categories(0, visible_helpable, "help", lang)),
            )
        except (FloodWait, FloodPremiumWait) as e:
            return await callback_query.answer(langs("cbfloodwait").format(client.gagal, e.value), True)
        except MessageNotModified:
            pass
    elif back_module_match:
        prev_page_num = int(back_module_match.group(1))
        category = back_module_match.group(2)

        if category != "all":
            filtered_helpable = {
                name: data for name, data in visible_helpable.items() if data["strings"][lang]["category"] == category
            }
        else:
            filtered_helpable = visible_helpable
        sub_category_text = langs("category_text").format(
            category,
            full,
            plan_teks,
            " ".join(prefix),
            len(filtered_helpable),
            text_help,
        )
        try:
            return await costum_cq(
                **{costum_text: sub_category_text},
                reply_markup=ikb(
                    paginate_modules(
                        prev_page_num,
                        filtered_helpable,
                        "help",
                        category,
                        lang,
                        langs,
                    )
                ),
            )
        except (FloodWait, FloodPremiumWait) as e:
            return await callback_query.answer(langs("cbfloodwait").format(client.gagal, e.value), True)
        except MessageNotModified:
            pass


async def callback_alert(_, callback_query, langs):
    uniq = callback_query.data.split("_")[1]
    alert_text = await ctx.db.get_var(uniq, f"{uniq}")
    if len(alert_text) > 200:
        return await callback_query.answer(
            langs("cbalert_text_tolong"),
            True,
        )

    if r"\n" in alert_text:
        alert_text = alert_text.replace(r"\n", "\n")

    if any(f"{{{word}}}" in alert_text for word in Tools.parse_words):
        alert_text = await parse_alert_text_simple(callback_query, alert_text)

    return await callback_query.answer(alert_text, True)


async def parse_alert_text_simple(callback_query, text: str) -> str:

    user = callback_query.from_user
    message = callback_query.message

    first = escape(user.first_name or "")
    last = escape(user.last_name or "")
    fullname = escape(f"{first} {last}".strip())
    mention = fullname
    username = "@" + escape(user.username) if user.username else mention
    user_id = user.id

    if message and message.chat:
        chatname = escape(message.chat.title or "Group")
    else:
        chatname = "Group"

    now = datetime.now()
    days_id = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
    months_id = [
        "Januari",
        "Februari",
        "Maret",
        "April",
        "Mei",
        "Juni",
        "Juli",
        "Agustus",
        "September",
        "Oktober",
        "November",
        "Desember",
    ]

    day_id = days_id[now.weekday()]
    date = now.strftime("%d")
    month_id = months_id[now.month - 1]
    year = now.strftime("%Y")
    hour = now.strftime("%H")
    minutes = now.strftime("%M")

    replacements = {
        "{first}": first,
        "{last}": last or first,
        "{fullname}": fullname,
        "{id}": str(user_id),
        "{mention}": mention,
        "{username}": username,
        "{chatname}": chatname,
        "{day}": day_id,
        "{date}": date,
        "{month}": month_id,
        "{year}": year,
        "{hour}": hour,
        "{minutes}": minutes,
    }

    for key, value in replacements.items():
        text = text.replace(key, value)

    return text


async def callback_cancel(client, callback_query, langs):
    pass

    data = callback_query.data.split()
    query = data[0]
    if query == "cancel_task":
        taskid = data[1]
        data_inline = ctx.state.get(f"inline_cancel {taskid}", f"inline_cancel {taskid}")
        if not data_inline:
            return await callback_query.answer(langs("cbmessage_not_found"), True)
        client_id = int(data_inline["me"])
        sudo_users = await ctx.db.get_list_from_var(client_id, "SUDOERS")
        if callback_query.from_user.id not in sudo_users and callback_query.from_user.id != client_id:
            return await callback_query.answer(langs("dont_click_not_member").format(client.me.username), True)
        if not ctx.task_manager.is_active(taskid, client_id):
            return await callback_query.answer(langs("cbtasks_not_found"), True)
        unpacked_data = unpackInlineMessage(callback_query.inline_message_id)
        message_id = unpacked_data["message_id"]
        chat_id = unpacked_data["chat_id"]
        userbot = ctx.session.get_session(client_id)
        if not userbot:
            return await callback_query.answer("Userbot is dead!!", True)
        await userbot.delete_messages(chat_id, message_id)
        ctx.task_manager.end_task(taskid, client_id)
        return await userbot.send_message(chat_id, text=langs("ended_task").format(userbot.sukses, taskid))

    elif query == "vctools":
        command = str(data[1])
        uniq = str(data[2])
        chat_id = int(data[3])
        user_id = callback_query.from_user.id
        userbot = ctx.session.get_session(user_id)
        data_vctools = ctx.state.get(uniq, uniq)
        if not data_vctools:
            return await callback_query.answer(langs("cbdata_not_found"), True)
        if not userbot:
            return await callback_query.answer("Userbot is dead!!", True)
        if command == "menu":
            info_chat = ctx.state.get(chat_id, chat_id)
            title = info_chat.get("title")
            teks = langs("vctools_result").format(title, chat_id)
            sub_buttons = ikb(
                [
                    [
                        (langs("btn_openmic"), f"vctools openmic {uniq} {chat_id}"),
                        (langs("btn_mutemic"), f"vctools mutemic {uniq} {chat_id}"),
                    ],
                    [
                        (langs("btn_lvc"), f"vctools leavevc {uniq} {chat_id}"),
                        (langs("btn_listos"), f"vctools listner {uniq} {chat_id}"),
                    ],
                    [(langs("btn_vctitle"), f"vctools vctitle {uniq} {chat_id}")],
                    [(langs("btn_back"), f"vctools back {uniq} {chat_id}")],
                ]
            )
            return await callback_query.edit_message_text(teks, reply_markup=sub_buttons)
        elif command == "back":
            data_vctools = ctx.state.get(uniq, uniq)
            targets = data_vctools.get("targets", [])
            teks = data_vctools.get("text", "")
            all_buttons = []
            for chat in targets:
                info_chat = await userbot.get_chat(chat)
                title = info_chat.title
                chat_id = info_chat.id
                all_buttons.append([(f"🎙 {title}", f"vctools menu {uniq} {chat_id}")])
            return await callback_query.edit_message_text(teks, reply_markup=ikb(all_buttons))
        elif command == "openmic":
            group_call = await userbot.get_call(chat_id)
            if not group_call:
                return await callback_query.answer(langs("cq_noacvc").format(title), True)
            info_chat = ctx.state.get(chat_id, chat_id)
            title = info_chat.get("title")
            try:
                await userbot.group_call.unmute(chat_id)
                return await callback_query.answer(langs("cq_micopn").format(title, chat_id))
            except Exception:
                return await callback_query.answer(langs("cq_noacvc").format(title), True)
        elif command == "mutemic":
            group_call = await userbot.get_call(chat_id)
            if not group_call:
                return await callback_query.answer(langs("cq_noacvc").format(title), True)
            info_chat = ctx.state.get(chat_id, chat_id)
            title = info_chat.get("title")
            try:
                await userbot.group_call.mute(chat_id)
                return await callback_query.answer(langs("cq_micmute").format(title, chat_id))
            except Exception:
                return await callback_query.answer(langs("cq_noacvc").format(title), True)
        elif command == "leavevc":
            group_call = await userbot.get_call(chat_id)
            if not group_call:
                return await callback_query.answer(langs("cq_noacvc").format(title), True)
            info_chat = ctx.state.get(chat_id, chat_id)
            title = info_chat.get("title")
            try:
                await userbot.group_call.leave_call(chat_id)
                return await callback_query.answer(langs("cq_lvc").format(title, chat_id))
            except Exception:
                return await callback_query.answer(langs("cq_noacvc").format(title), True)
        elif command == "vctitle":
            info_chat = ctx.state.get(chat_id, chat_id)
            title = info_chat.get("title")
            group_call = await userbot.get_call(chat_id)
            if not group_call:
                return await callback_query.answer(langs("cq_noacvc").format(title), True)
            try:
                new_title = await ctx.bot.ask(
                    callback_query.message.chat.id,
                    langs("new_titlevc_ask").format(title),
                    timeout=120,
                    filters=filters.text,
                )
            except ListenerTimeout:
                return await ctx.bot.send_message(callback_query.message.chat.id, langs("canceled_proses"))
            new_title = new_title.text.strip()
            try:
                await userbot.invoke(
                    raw.functions.phone.EditGroupCallTitle(
                        call=InputGroupCall(id=group_call.id, access_hash=group_call.access_hash),
                        title=new_title,
                    )
                )
                return await callback_query.answer(langs("cq_canged_vctitle").format(new_title, title), True)
            except Exception as e:
                return await callback_query.answer(langs("cberror").format(ctx.bot.gagal, str(e)), True)
        elif command == "listner":
            info_chat = ctx.state.get(chat_id, chat_id)
            title = info_chat.get("title")
            group_call = await userbot.get_call(chat_id)
            if not group_call:
                return await callback_query.answer(langs("cq_noacvc").format(title), True)
            call_title = group_call.title
            userbot.group_call.cache_peer(chat_id)
            participants = await userbot.group_call.get_participants(chat_id)
            mentions = []
            for participant in participants:
                user_id = participant.user_id
                try:
                    user = await userbot.get_users(user_id)
                    mention = user.mention
                    volume = participant.volume
                    status = (
                        langs("vctools_participant_mute") if participant.muted else langs("vctools_participant_speak")
                    )
                    mentions.append(f"<b>{mention} | status: <code>{status}</code> | volume: <code>{volume}</code></b>")
                except Exception as er:
                    mentions.append(langs("cberror").format(ctx.bot.gagal, str(er)))

            total_participants = len(participants)
            if total_participants == 0:
                return await callback_query.answer(langs("vctools_no_participant").format(title), True)

            mentions_text = "\n".join(
                [
                    (f"➜ {mention}" if i < total_participants - 1 else f"╰➤ {mention}")
                    for i, mention in enumerate(mentions)
                ]
            )

            text = langs("cbvctools_listeners").format(title, total_participants, call_title, mentions_text)
            sub_buttons = ikb(
                [
                    [
                        (langs("btn_openmic"), f"vctools openmic {uniq} {chat_id}"),
                        (langs("btn_mutemic"), f"vctools mutemic {uniq} {chat_id}"),
                    ],
                    [
                        (langs("btn_lvc"), f"vctools leavevc {uniq} {chat_id}"),
                        (langs("btn_listos"), f"vctools listner {uniq} {chat_id}"),
                    ],
                    [(langs("btn_vctitle"), f"vctools vctitle {uniq} {chat_id}")],
                    [(langs("btn_back"), f"vctools back {uniq} {chat_id}")],
                ]
            )
            try:
                return await callback_query.edit_message_text(text, reply_markup=sub_buttons)
            except MessageNotModified:
                pass


async def cb_markdown(client, callback_query, langs):
    await callback_query.answer()
    data = callback_query.data.split("_")[1]
    user_id = callback_query.from_user.id
    cekpic = await ctx.db.get_var(user_id, "HELP_LOGO")
    costum_cq = callback_query.edit_message_caption if cekpic else callback_query.edit_message_text
    costum_text = "caption" if cekpic else "text"
    prev_page_num = ctx.state.get(user_id, "prev_page_num")
    category = ctx.state.get(user_id, "current_category")
    if data == "format":
        try:
            button = ikb(
                [
                    [
                        (langs("btn_formatting"), "markdown_format"),
                        (langs("btn_fillings"), "markdown_fillings"),
                    ],
                    [
                        (langs("btn_back"), f"help_back_module({prev_page_num},{category})"),
                    ],
                ]
            )
            return await costum_cq(
                **{costum_text: langs("text_formatting")},
                reply_markup=button,
                disable_web_page_preview=True,
                parse_mode=enums.ParseMode.MARKDOWN,
            )

        except (FloodWait, FloodPremiumWait) as e:
            return await callback_query.answer(langs("cbfloodwait").format(client.gagal, e.value), True)

        except MessageNotModified:
            pass
    elif data == "fillings":
        try:
            button = ikb(
                [
                    [
                        (langs("btn_formatting"), "markdown_format"),
                        (langs("btn_fillings"), "markdown_fillings"),
                    ],
                    [
                        (langs("btn_back"), f"help_back_module({prev_page_num},{category})"),
                    ],
                ]
            )
            return await costum_cq(
                **{costum_text: langs("text_formatting")},
                reply_markup=button,
            )
        except (FloodWait, FloodPremiumWait) as e:
            return await callback_query.answer(langs("cbfloodwait").format(client.gagal, e.value), True)

        except MessageNotModified:
            pass
        except MediaCaptionTooLong:
            return await callback_query.answer(langs("cbmediacaption_tolong"), True)


async def del_userbot(_, callback_query, langs):
    user_id = callback_query.from_user.id
    if user_id not in SUDO_OWNERS:
        return
    try:
        show = await ctx.bot.get_users(callback_query.data.split()[1])
        get_id = show.id
        get_mention = f"<a href=tg://user?id={get_id}>{show.first_name} {show.last_name or ''}</a>"
    except Exception:
        get_id = int(callback_query.data.split()[1])
        get_mention = f"<a href=tg://user?id={get_id}>Userbot</a>"
    X = ctx.session.get_session(get_id)
    if X:
        await ctx.db.remove_ubot(X.me.id)
        await ctx.db.rem_expired_date(X.me.id)
        await ctx.db.revoke_token(X.me.id, deleted=True)
        ctx.session.remove_session(X.me.id)
        try:
            await X.log_out()
        except Exception:
            pass
        return await ctx.bot.send_message(
            LOG_SELLER,
            langs("deleted_user").format(get_mention),
        )


async def tools_acc(_, callback_query, langs):
    data = callback_query.data
    parts = data.split()
    if len(parts) > 1:
        acc_data = parts[1].split("-")
        if len(acc_data) >= 2:
            user_id_acc = acc_data[0]
            count = int(acc_data[1])

            await callback_query.edit_message_text(
                await MessageHelpers.userbot_detail(count),
                reply_markup=ButtonUtils.userbot_list(
                    user_id_acc,
                    count,
                    ctx.session.get_count(),
                ),
            )


async def page_acc(_, callback_query, langs):
    data = callback_query.data.split()
    count = int(data[1])
    return await callback_query.edit_message_text(
        await MessageHelpers.userbot_list(count),
        reply_markup=ButtonUtils.account_list(count),
    )


async def acc_page(_, callback_query, langs):
    data = callback_query.data
    parts = data.split()
    if len(parts) > 1:
        start_index = int(parts[1])
        await callback_query.edit_message_text(
            await MessageHelpers.userbot_list(start_index),
            reply_markup=ButtonUtils.account_list(start_index),
        )


async def prevnext_userbot(_, callback_query, langs):
    await callback_query.answer()
    query = callback_query.data.split()
    count = int(query[1])
    if query[0] == "prev_ub":
        count -= 1
    else:
        count += 1
    try:
        count = max(0, min(count, ctx.session.get_count() - 1))
        user_id_acc = ctx.session.get_list()[count]
        await callback_query.edit_message_text(
            await MessageHelpers.userbot_detail(count),
            reply_markup=ButtonUtils.userbot_list(user_id_acc, count, ctx.session.get_count()),
        )
    except Exception as e:
        return f"Error: {e}"


async def tools_userbot(_, callback_query, langs):
    await callback_query.answer()
    user_id = callback_query.from_user.id
    query = callback_query.data.split()
    if user_id not in SUDO_OWNERS:
        return
    query_data = int(query[1])
    logger.info(f"Query data: {query_data}")
    session_list = ctx.session.get_list()
    count = session_list[query_data]
    logger.info(f"Userbot count: {count}")
    X = ctx.session.get_session(count)
    if X:
        buttons = ButtonUtils.userbot_list(X.me.id, query_data, ctx.session.get_count())
        if query[0] == "get_otp":
            async for otp in X.search_messages(777000, limit=1):
                try:
                    if not otp.text:
                        await callback_query.answer("❌ Kode tidak ditemukan", True)
                    else:
                        await callback_query.edit_message_text(otp.text, reply_markup=buttons)
                        return await X.delete_messages(X.me.id, otp.id)
                except Exception as error:
                    return await callback_query.answer(error, True)
        elif query[0] == "get_phone":
            try:
                return await callback_query.edit_message_text(
                    f"<b>📲 Nomer telepon <code>{X.me.id}</code> adalah <code>{X.me.phone_number}</code></b>",
                    reply_markup=buttons,
                )
            except Exception as error:
                return await callback_query.answer(error, True)
        elif query[0] == "get_faktor":
            code = await ctx.db.get_var(X.me.id, "PASSWORD")
            if code is None:
                return await callback_query.answer("🔐 Kode verifikasi 2 langkah tidak ditemukan", True)
            else:
                return await callback_query.edit_message_text(
                    f"<b>🔐 Kode verifikasi 2 langkah pengguna <code>{X.me.id}</code> adalah : <code>{code}</code></b>",
                    reply_markup=buttons,
                )
        elif query[0] == "ub_deak":
            if user_id not in KYNAN:
                return await callback_query.answer(
                    f"<b>GAUSAH REWEL YA ANJING! {callback_query.from_user.first_name} {callback_query.from_user.last_name or ''}",
                    True,
                )
            return await callback_query.edit_message_reply_markup(
                reply_markup=(ButtonUtils.deak(X.me.id, int(query[1])))
            )
        elif query[0] == "deak_akun":
            if user_id not in KYNAN:
                return
            ctx.session.remove_session(int(query[1]))
            await X.invoke(raw.functions.account.DeleteAccount(reason="madarchod hu me"))
            return await callback_query.edit_message_text(MessageHelpers.deak(X), reply_markup=buttons)
    else:
        return await callback_query.answer("❌ Client tidak ditemukan", True)


async def contact_admins(_, message, langs):
    reply_text = langs("contact_admins")
    reply_markup = ikb([[(langs("btn_back"), "starthome")]])
    return await message.edit_or_reply(reply_text, reply_markup=reply_markup)


async def closed_user(_, callback_query, langs):
    if not callback_query.from_user:
        return await callback_query.answer()

    try:
        split = callback_query.data.split(maxsplit=1)[1]
        data = ctx.state.get(split, split)
        if not data:
            return await callback_query.answer(langs("cbdata_not_found"), True)
        logger.info(f"Data close cbuser: {data}")
        client_id = int(data["me"])
        chat_id = int(data["chat"])
        message_id = int(data["_id"])
        sudo_users = await ctx.db.get_list_from_var(client_id, "SUDOERS")
        if callback_query.from_user.id not in sudo_users and callback_query.from_user.id != client_id:
            return await callback_query.answer(langs("dont_click_not_member").format(ctx.bot.me.username), True)
        userbot = ctx.session.get_session(client_id)
        if not userbot:
            return
        return await userbot.delete_messages(chat_id, message_id)
    except Exception:
        raise


async def pm_warn(_, callback_query, langs):
    data = callback_query.data.split()
    user_id = callback_query.from_user.id
    query = str(data[1])
    client = int(data[2])
    target = int(data[3])
    uniq = str(data[4])
    try:
        userbot = ctx.session.get_session(client)
        if query == "warns":
            Flood = ctx.state.get(client, target)
            pm_warns = await ctx.db.get_var(client, "PMLIMIT") or LIMIT
            return await callback_query.answer(
                langs("cq_pmpermit_warn").format(Flood, pm_warns),
                True,
            )
        elif query == "block":
            if user_id != client:
                return await callback_query.answer(langs("dont_click_not_member").format(ctx.bot.me.username), True)
            report_text = (
                "This user spreads fake news, misleads people, thereby inciting aggression "
                "and calling for war between nations. The account contains violent threats "
                "and promotes harmful content. Under platform guidelines, this account "
                "should be suspended. Please review and take appropriate action."
            )

            peer = await userbot.resolve_peer(target)
            await userbot.invoke(
                raw.functions.account.ReportPeer(
                    peer=peer,
                    reason=raw.types.InputReportReasonOther(),
                    message=report_text,
                )
            )
            await userbot.invoke(raw.functions.messages.DeleteHistory(peer=peer, max_id=0, revoke=True))
            if flood.get(str(target)):
                del flood[str(target)]
            return await userbot.block_user(target)
        elif query == "approve":
            if user_id != client:
                return await callback_query.answer(langs("dont_click_not_member").format(ctx.bot.me.username), True)
            await ctx.db.add_to_var(client, "PM_OKE", target)
            ctx.state.delete(client, target)
            try:
                if flood.get(str(target)):
                    del flood[str(target)]
                data_todelete = ctx.state.get(
                    f"pmpermit_inline {uniq} {target}",
                    f"pmpermit_inline {uniq} {target}",
                )
                chat_id = int(data_todelete.get("chat"))
                msgid = int(data_todelete.get("_id"))
                return await userbot.delete_messages(chat_id, msgid)
            except Exception:
                pass
        elif query == "disapprove":
            if user_id != client:
                return await callback_query.answer(langs("dont_click_not_member").format(ctx.bot.me.username), True)
            try:
                data_todelete = ctx.state.get(
                    f"pmpermit_inline {uniq} {target}",
                    f"pmpermit_inline {uniq} {target}",
                )
                chat_id = int(data_todelete.get("chat"))
                msgid = int(data_todelete.get("_id"))
                return await userbot.delete_messages(chat_id, msgid)
            except Exception:
                pass
    except Exception:
        raise


async def get_bio(_, callback_query, langs):
    getid = int(callback_query.data.split("_")[1])
    data = ctx.state.get(getid, "bio")
    if not data:
        return await callback_query.answer(langs("cbdata_not_found"), True)
    return await callback_query.answer(data, True)


async def cb_notes(client, callback_query, langs):
    data = callback_query.data.split("_")
    type_mapping = {
        "photo": InputMediaPhoto,
        "video": InputMediaVideo,
        "animation": InputMediaAnimation,
        "audio": InputMediaAudio,
        "document": InputMediaDocument,
    }
    try:
        notetag = data[-2].replace("cb_", "")
        uniqs = data[-1]
        data_state = ctx.state.get(uniqs, uniqs)
        if not data_state:
            await callback_query.answer(langs("cbdata_not_found"), True)
            return
        client_id = int(data_state["client_id"])

        noteval = await ctx.db.get_var(client_id, notetag, "notes")
        if not noteval:
            await callback_query.answer(langs("cbdata_not_found"), True)
            return
        userbot = ctx.session.get_session(client_id)
        if not userbot:
            return await callback_query.answer("Userbot is dead!!", True)
        unpack = unpackInlineMessage(callback_query.inline_message_id)
        int(unpack["message_id"])
        int(unpack["chat_id"])

        # message = await userbot.get_messages(chatid, msgid)
        # print(message)
        tks = noteval["result"].get("text")
        note_type = noteval["type"]
        file_id = noteval.get("file_id")
        note, button = ButtonUtils.parse_msg_buttons(tks)
        teks = await Tools.escape_filter(callback_query, note, Tools.parse_words, target_chat_id=None)
        button = await ButtonUtils.create_inline_keyboard(button, uniqs)
        close_button = ikb([[(langs("btn_close"), f"close inline_notes {uniqs}")]])
        for row in close_button.inline_keyboard:
            button.inline_keyboard.append(row)
        try:
            if note_type in type_mapping and file_id:
                InputMediaType = type_mapping[note_type]
                media = InputMediaType(media=file_id, caption=teks)
                return await callback_query.edit_message_media(media=media, reply_markup=button)

            elif note_type == "text":
                return await callback_query.edit_message_text(text=teks, reply_markup=button)

            # else:
            #    await callback_query.edit_message_caption(caption=teks, reply_markup=button)

        except (FloodWait, FloodPremiumWait) as e:
            return await callback_query.answer(langs("cbfloodwait").format(client.gagal, e.value), True)
        except MessageNotModified:
            pass

    except Exception as er:
        return await callback_query.answer(langs("cberror").format(client.gagal, str(er)), True)


async def get_font(client, callback_query, langs):
    if not callback_query.from_user:
        return await callback_query.answer()
    data = str(callback_query.data.split()[1])
    new = str(callback_query.data.split()[2])
    user_id = callback_query.from_user.id
    user_data = ctx.state.get(f"inline_font {data}", f"inline_font {data}")
    client_id = int(user_data["me"])
    sudo_users = await ctx.db.get_list_from_var(client_id, "SUDOERS")
    if user_id not in sudo_users and user_id != client_id:
        return await callback_query.answer(langs("dont_click_not_member").format(client.me.username), True)
    try:
        text = ctx.state.get(data, "FONT")
        get_new_font = gens_font(new, text)
        await callback_query.answer(langs("cbproses_msg").format(client.proses), True)
        return await callback_query.edit_message_text(get_new_font)
    except Exception as error:
        return await callback_query.answer(langs("cberror").format(client.gagal, str(error)), True)


async def prev_font(client, callback_query, langs):
    if not callback_query.from_user:
        return await callback_query.answer()
    get_id = str(callback_query.data.split()[1])
    user_id = callback_query.from_user.id
    user_data = ctx.state.get(f"inline_font {get_id}", f"inline_font {get_id}")
    client_id = int(user_data["me"])
    sudo_users = await ctx.db.get_list_from_var(client_id, "SUDOERS")
    if user_id not in sudo_users and user_id != client_id:
        return await callback_query.answer(langs("dont_click_not_member").format(client.me.username), True)

    try:

        current_batch = int(callback_query.data.split()[2])
        prev_batch = current_batch - 1

        if prev_batch < 0:
            prev_batch = len(query_fonts) - 1

        keyboard = ButtonUtils.create_font_keyboard(query_fonts[prev_batch], get_id, prev_batch)

        buttons = ikb(keyboard)
        return await callback_query.edit_message_reply_markup(reply_markup=buttons)
    except Exception as error:
        return await callback_query.answer(langs("cberror").format(client.gagal, str(error)), True)


async def next_font(client, callback_query, langs):
    if not callback_query.from_user:
        return await callback_query.answer()
    get_id = str(callback_query.data.split()[1])
    user_id = callback_query.from_user.id
    user_data = ctx.state.get(f"inline_font {get_id}", f"inline_font {get_id}")
    client_id = int(user_data["me"])
    sudo_users = await ctx.db.get_list_from_var(client_id, "SUDOERS")
    if user_id not in sudo_users and user_id != client_id:
        return await callback_query.answer(langs("dont_click_not_member").format(client.me.username), True)
    try:
        current_batch = int(callback_query.data.split()[2])
        next_batch = current_batch + 1

        if next_batch >= len(query_fonts):
            next_batch = 0

        keyboard = ButtonUtils.create_font_keyboard(query_fonts[next_batch], get_id, next_batch)

        buttons = ikb(keyboard)
        return await callback_query.edit_message_reply_markup(reply_markup=buttons)
    except Exception as error:
        return await callback_query.answer(langs("cberror").format(client.gagal, str(error)), True)


async def refresh_cat(client, callback_query, langs):
    if not callback_query.from_user:
        return await callback_query.answer()
    if callback_query.from_user.id not in ctx.session.get_list():
        return await callback_query.answer(langs("dont_click_not_member").format(ctx.bot.me.username), True)
    uniq = str(callback_query.data.split("_")[2])
    await callback_query.answer(langs("cbproses_msg").format(client.proses), True)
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
            await callback_query.edit_message_animation(
                cat_url,
                caption="<blockquote><b>Meow 😽</b></blockquote>",
                reply_markup=buttons,
            )
        else:
            await callback_query.edit_message_media(
                InputMediaPhoto(media=cat_url, caption="<blockquote><b>Meow 😽</b></blockquote>"),
                reply_markup=buttons,
            )
    else:
        await callback_query.edit_message_text(langs("cberror").format(client.gagal, r.status_code))


async def bola_date(_, callback_query, langs):
    if not callback_query.from_user:
        return await callback_query.answer()
    if callback_query.from_user.id not in ctx.session.get_list():
        return await callback_query.answer(langs("dont_click_not_member").format(ctx.bot.me.username), True)

    split = callback_query.data.split()
    if len(split) > 1:
        state_key = split[1]
        stored_data = ctx.state.get(state_key, state_key)

        buttons = []
        temp_row = []
        for liga_date in stored_data:
            button = (
                liga_date["LigaDate"],
                f"bola_matches {state_key} {liga_date['LigaDate']}",
                "callback_data",
            )
            temp_row.append(button)

            if len(temp_row) == 3:
                buttons.append(temp_row)
                temp_row = []

        if temp_row:
            buttons.append(temp_row)
        keyboard = ikb(buttons)

        return await callback_query.edit_message_text(
            text=langs("inline_bola"),
            reply_markup=keyboard,
            disable_web_page_preview=True,
        )
    return await callback_query.answer(langs("cbdata_not_found"), True)


async def bola_matches(_, callback_query, langs):
    if not callback_query.from_user:
        return await callback_query.answer()
    if callback_query.from_user.id not in ctx.session.get_list():
        return await callback_query.answer(langs("dont_click_not_member").format(ctx.bot.me.username), True)
    split = callback_query.data.split()
    if len(split) > 2:
        state_key = split[1]
        selected_date = split[2]
        stored_data = ctx.state.get(state_key, "jadwal_bola")

        date_matches = next(
            (date for date in stored_data if date["LigaDate"].split()[0] == selected_date.split()[0]),
            None,
        )

        if date_matches:
            text = langs("cb_bola_match").format(selected_date)
            for league in date_matches["LigaItem"]:
                text += f"🏆 {league['NameLiga']}\n"
                for match in league["Match"]:
                    text += f"⚽ {match['team']} at {match['time']}\n"

            buttons = [
                [(langs("btn_back"), f"bola_date {state_key}")],
            ]
            keyboard = ikb(buttons)

            return await callback_query.edit_message_text(
                text=f"<blockquote><b>{text}</b></blockquote>",
                reply_markup=keyboard,
                disable_web_page_preview=True,
            )
        return await callback_query.answer(langs("cbdata_not_found"), True)


async def rest_anime(_, callback_query, langs):
    if not callback_query.from_user:
        return await callback_query.answer()
    if callback_query.from_user.id not in ctx.session.get_list():
        return await callback_query.answer(langs("dont_click_not_member").format(ctx.bot.me.username), True)
    data = callback_query.data.split("_")
    page = int(data[1])
    uniq = str(data[2])
    berita = ctx.state.get(uniq, "anime")
    berita = berita["anime"]
    if not berita:
        await callback_query.answer(langs("cbdata_not_found"), True)
        return
    total_photos = len(berita)
    if page < 0 or page >= total_photos:
        await callback_query.answer(langs("cbdata_not_found"), True)
        return
    buttons = []
    nav_buttons = []
    if page > 0:
        nav_buttons.append((langs("btn_play_prev"), f"restanime_{page - 1}_{uniq}"))
    if page < total_photos - 1:
        nav_buttons.append((langs("btn_play_next"), f"restanime_{page + 1}_{uniq}"))
    if nav_buttons:
        buttons.append(nav_buttons)
    title = berita[page].get("title", "-")
    thumb = berita[page].get("thumbnail", "-")
    episode = berita[page].get("episode", "-")
    release = berita[page].get("release", "-")
    link = berita[page].get("link", "-")
    caption = langs("cq_anime_rest").format(title, episode, release, link)
    reply_markup = ikb(buttons)
    return await callback_query.edit_message_media(
        media=InputMediaPhoto(media=thumb, caption=caption),
        reply_markup=reply_markup,
    )


async def rest_donghua(_, callback_query, langs):
    if not callback_query.from_user:
        return await callback_query.answer()
    if callback_query.from_user.id not in ctx.session.get_list():
        return await callback_query.answer(langs("dont_click_not_member").format(ctx.bot.me.username), True)
    data = callback_query.data.split("_")
    page = int(data[1])
    uniq = str(data[2])
    berita = ctx.state.get(uniq, "donghua")
    if not berita:
        await callback_query.answer(langs("cbdata_not_found"), True)
        return
    total_photos = len(berita)
    if page < 0 or page >= total_photos:
        await callback_query.answer(langs("cbdata_not_found"), True)
        return
    buttons = []
    nav_buttons = []
    if page > 0:
        nav_buttons.append((langs("btn_play_prev"), f"restdonghua_{page - 1}_{uniq}"))
    if page < total_photos - 1:
        nav_buttons.append((langs("btn_play_next"), f"restdonghua_{page + 1}_{uniq}"))
    if nav_buttons:
        buttons.append(nav_buttons)
    title = berita[page].get("title")
    episode = berita[page].get("episode")
    url = berita[page].get("url")
    judul = langs("cq_donghua_rest").format(title, episode, url)
    thumb = berita[page].get("cover")
    reply_markup = ikb(buttons)
    return await callback_query.edit_message_media(
        media=InputMediaPhoto(media=thumb, caption=judul),
        reply_markup=reply_markup,
    )


async def rest_comic(_, callback_query, langs):
    if not callback_query.from_user:
        return await callback_query.answer()
    if callback_query.from_user.id not in ctx.session.get_list():
        return await callback_query.answer(langs("dont_click_not_member").format(ctx.bot.me.username), True)
    data = callback_query.data.split("_")
    page = int(data[1])
    uniq = str(data[2])
    berita = ctx.state.get(uniq, "comic")
    if not berita:
        await callback_query.answer(langs("cbdata_not_found"), True)
        return
    total_photos = len(berita)
    if page < 0 or page >= total_photos:
        await callback_query.answer(langs("cbdata_not_found"), True)
        return
    buttons = []
    nav_buttons = []
    if page > 0:
        nav_buttons.append((langs("btn_play_prev"), f"restcomic_{page - 1}_{uniq}"))
    if page < total_photos - 1:
        nav_buttons.append((langs("btn_play_next"), f"restcomic_{page + 1}_{uniq}"))
    if nav_buttons:
        buttons.append(nav_buttons)
    title = berita[page].get("title")
    chapter = berita[page].get("chapters", [{}])[0]
    episode = chapter.get("title", "-")
    date = chapter.get("date", "-")
    chapter_url = chapter.get("url", "")
    if "https://komiku.id" in chapter_url and not chapter_url.startswith("https://komiku.id/"):
        chapter_url = chapter_url.replace("https://komiku.id", "https://komiku.id/")
    judul = langs("cq_komic_rest").format(title, episode, chapter_url, date)
    reply_markup = ikb(buttons)
    await callback_query.edit_message_text(judul, reply_markup=reply_markup)


async def news_(_, callback_query, langs):
    if not callback_query.from_user:
        return await callback_query.answer()
    if callback_query.from_user.id not in ctx.session.get_list():
        return await callback_query.answer(langs("dont_click_not_member").format(ctx.bot.me.username), True)
    data = callback_query.data.split("_")
    page = int(data[1])
    uniq = str(data[2])
    berita = ctx.state.get(uniq, "news")
    if not berita:
        await callback_query.answer(langs("cdata_not_found"), True)
        return
    total_photos = len(berita)
    if page < 0 or page >= total_photos:
        await callback_query.answer(langs("cbdata_not_found"), True)
        return
    buttons = []
    nav_buttons = []
    buttons.append([(langs("btn_link_web"), f"{berita[page]['link']}", "url")])
    if page > 0:
        nav_buttons.append((langs("btn_play_prev"), f"news_{page - 1}_{uniq}"))
    if page < total_photos - 1:
        nav_buttons.append((langs("btn_play_next"), f"news_{page + 1}_{uniq}"))
    if nav_buttons:
        buttons.append(nav_buttons)
    title = berita[page]["title"]
    date = berita[page].get("time", "-")
    thumb = berita[page]["image_thumbnail"]
    content = berita[page]["content"]
    clean_content = content[:500]
    judul = langs("cq_news_rest").format(title, date, clean_content)
    reply_markup = ikb(buttons)
    return await callback_query.edit_message_media(
        media=InputMediaPhoto(media=thumb, caption=judul),
        reply_markup=reply_markup,
    )


async def chatai_with_chatgpt_normal(_, query, uniq, langs):
    data = ctx.state.get(uniq, uniq)
    client_id = int(data["client_id"])
    data_todel = ctx.state.get(f"inline_chatai {uniq}", f"inline_chatai {uniq}")
    chat_id = int(data_todel["chat"])
    ids = int(data_todel["_id"])
    userbot = ctx.session.get_session(client_id)
    try:
        await userbot.delete_messages(
            chat_id,
            ids,
        )
    except Exception:
        pass
    await query.answer()
    if chat_id not in CONVERSATIONS:
        CONVERSATIONS[chat_id] = {"type": "text", "history": []}
    prompt = data["prompt"]
    try:
        while chat_id in CONVERSATIONS:
            if chat_id not in CONVERSATIONS:
                break
            try:
                messages_payload = [
                    {
                        "role": "system",
                        "content": "Kamu adalah asisten paling canggih yang berbahasa Indonesia gaul, dan jangan gunakan bahasa inggris sebelum saya memulai duluan",
                    },
                    {
                        "role": "assistant",
                        "content": (
                            "Kamu adalah asisten paling canggih yang berbahasa Indonesia gaul, dan jangan gunakan bahasa inggris sebelum saya memulai duluan."
                        ),
                    },
                    {"role": "user", "content": HTML.clean_text(prompt)},
                ]
                payload = {"message": messages_payload, "apikey": API_BOTCAHX}
                r = await Tools.fetch.post("https://api.botcahx.eu.org/api/search/openai-custom", json=payload)
                if r.status_code == 200:
                    result = r.json().get("result")
                    CONVERSATIONS[chat_id]["history"].append({"prompt": prompt, "response": result})
                    if len(result) > 4096:
                        with open(f"{prompt.split()[1]}.txt", "wb") as file:
                            file.write(result.encode("utf-8"))
                        reply = await userbot.send_document(chat_id, f"{prompt.split()[1]}.txt")
                        next_message = await userbot.ask(
                            chat_id=chat_id,
                            text=langs("ai_ask_with").format("ChatGpt", prompt),
                            filters=filters.text,
                            timeout=120,
                            reply_to_message_id=reply.id,
                            user_id=userbot.me.id,
                        )
                    else:
                        if len(result) > 496:
                            caption = f"<blockquote expandable>{result}</blockquote>"
                        else:
                            caption = f"<blockquote>{result}</blockquote>"
                        next_message = await userbot.ask(
                            chat_id=chat_id,
                            text=langs("ai_ask_with_2").format("ChatGpt", prompt, caption),
                            filters=filters.text,
                            timeout=120,
                            user_id=userbot.me.id,
                        )
                        if not next_message.text and not next_message.caption:
                            continue
                        if next_message.text.lower() == "stopped ask":
                            await next_message.reply(langs("conversation_ended"))
                            break
                        prompt = next_message.text
                else:
                    return await userbot.send_message(
                        chat_id, langs("error_status").format(userbot.gagal, r.status_code)
                    )
            except ListenerTimeout:
                return await userbot.send_message(chat_id, langs("conversation_timeout"))
            except Exception as e:
                logger.error(traceback.format_exc())
                return await userbot.send_message(chat_id, langs("error").format(userbot.gagal, str(e)))
    except Exception:
        logger.error(traceback.format_exc())


async def chat_gpt(client, query, langs):
    if not query.from_user:
        return await query.answer()
    mode = str(query.data.split("_")[1])
    uniq = str(query.data.split("_")[2])
    data = ctx.state.get(uniq, uniq)
    if not data:
        return await query.answer(langs("cbdata_not_found"), True)
    client_id = int(data["client_id"])
    sudo_users = await ctx.db.get_list_from_var(client_id, "SUDOERS")
    if query.from_user.id not in sudo_users and query.from_user.id != client_id:
        return await query.answer(langs("dont_click_not_member").format(ctx.bot.me.username), True)
    if mode == "normal":
        return await chatai_with_chatgpt_normal(client, query, uniq, langs)
    elif mode == "audio":
        msg = langs("cq_chatgpt_audio")
        models = [
            "alloy",
            "echo",
            "fable",
            "onyx",
            "nova",
            "shimmer",
            "coral",
            "verse",
            "ballad",
            "ash",
            "sage",
            "amuch",
            "dan",
            "elan",
        ]

        buttons = []
        row = []
        for idx, model in enumerate(models, 1):
            row.append((model.capitalize(), f"gptvoice_{model}_{uniq}"))
            if idx % 3 == 0:
                buttons.append(row)
                row = []
        if row:
            buttons.append(row)
        reply_markup = ikb(buttons)
        return await query.edit_message_text(msg, reply_markup=reply_markup)


async def gpt_voice(_, callback_query, langs):
    if not callback_query.from_user:
        return await callback_query.answer()
    data = callback_query.data.split("_")
    args = str(data[1])
    uniq = str(data[2])
    query = ctx.state.get(uniq, uniq)
    if not query:
        return await callback_query.answer(langs("cbdata_not_found"), True)
    client_id = int(query["client_id"])
    sudo_users = await ctx.db.get_list_from_var(client_id, "SUDOERS")
    if callback_query.from_user.id not in sudo_users and callback_query.from_user.id != client_id:
        return await callback_query.answer(langs("dont_click_not_member").format(ctx.bot.me.username), True)
    data_todel = ctx.state.get(f"inline_chatai {uniq}", f"inline_chatai {uniq}")
    chat_id = int(data_todel["chat"])
    ids = int(data_todel["_id"])
    userbot = ctx.session.get_session(client_id)
    try:
        await userbot.delete_messages(
            chat_id,
            ids,
        )
    except Exception:
        pass
    await callback_query.answer()
    if chat_id not in CONVERSATIONS:
        CONVERSATIONS[chat_id] = []
    prompt = query["prompt"]
    while chat_id in CONVERSATIONS:
        if chat_id not in CONVERSATIONS:
            break

        try:
            headers = {"mg-apikey": API_MAELYN}
            params = {"q": prompt, "model": args}
            url = "https://api.maelyn.sbs/api/chatgpt/audio"
            response = await Tools.fetch.get(url, headers=headers, params=params)
            if response.status_code != 200:
                return await userbot.send_message(
                    chat_id, langs("error_status").format(userbot.gagal, response.status_code)
                )
            data = response.json()
            result_data = data.get("result")
            audio = result_data["url"]
            CONVERSATIONS[chat_id].append(audio)
            reply = await userbot.send_audio(chat_id, audio)
            next_message = await userbot.ask(
                chat_id=chat_id,
                text=langs("ai_ask_with").format("ChatGpt", prompt),
                filters=filters.text,
                timeout=120,
                reply_to_message_id=reply.id,
                user_id=userbot.me.id,
            )
            if not next_message.text and not next_message.caption:
                continue
            if next_message.text.lower() == "stopped ask":
                await next_message.reply(langs("conversation_ended"))
                break
            prompt = next_message.text
        except ListenerTimeout:
            return await next_message.reply(langs("conversation_timeout"))


async def cek_expired_cb(_, cq, langs):
    user_id = int(cq.data.split()[1])
    try:
        expired = await ctx.db.get_expired_date(user_id)
        habis = expired.astimezone(WaktuJakarta).strftime("%Y-%m-%d %H:%M")
        return await cq.answer(f"⏳ Waktu: {habis}", True)
    except Exception:
        return await cq.answer("✅ Sudah tidak aktif", True)


async def closed_bot(client, cq, _langs):
    await cq.answer()
    if await ctx.db.get_var(cq.from_user.id, "is_bot"):
        await ctx.db.remove_var(cq.from_user.id, "is_bot")
        await ctx.db.remove_var(cq.from_user.id, "is_bot_pro")
    try:
        unpacked = unpackInlineMessage(cq.inline_message.id)
        chat_id = int(unpacked["chat_id"])
        message_id = int(unpacked["message_id"])
        await client.delete_messages(chat_id, message_id)
    except Exception:
        try:
            return await cq.message.delete()
        except Exception:
            pass


async def viewchord(client, callback, langs):
    if not callback.from_user:
        return await callback.answer()
    if callback.from_user.id not in ctx.session.get_list():
        return await callback.answer(langs("dont_click_not_member").format(ctx.bot.me.username), True)
    try:
        parts = callback.data.split("_", 2)
        if len(parts) != 3:
            return await callback.answer(langs("cbdata_not_found"), True)

        _, index_str, uniq = parts
        index = int(index_str)

        data = ctx.state.get(uniq, "chord") or []
        if index < 0 or index >= len(data):
            return await callback.answer(langs("cbdata_not_found"), True)

        song = data[index]
        text = langs("cq_chord").format(song["title"], song["artist"], song["link"], song["detail"][:4000])
        nav_buttons = [("🎵 {}".format(i + 1), f"viewchord_{i}_{uniq}") for i in range(len(data))]
        nav_layout = [nav_buttons[i : i + 5] for i in range(0, len(nav_buttons), 5)]

        return await callback.edit_message_text(text, reply_markup=ikb(nav_layout), disable_web_page_preview=True)
    except MessageNotModified:
        return await callback.answer()
    except Exception as er:
        logger.error(traceback.format_exc())
        return await callback.answer(langs("cberror").format(client.gagal, str(er)), True)


async def an1cb(_, callback_query, langs):
    if not callback_query.from_user:
        return await callback_query.answer()
    if callback_query.from_user.id not in ctx.session.get_list():
        return await callback_query.answer(langs("dont_click_not_member").format(ctx.bot.me.username), True)
    data = callback_query.data.split("_")
    page = int(data[1])
    uniq = str(data[2])
    result = ctx.state.get(uniq, uniq)
    if not result:
        await callback_query.answer(langs("cbdata_not_found"), True)
        return
    total_result = len(result)
    if page < 0 or page >= total_result:
        return await callback_query.answer(langs("cbdata_not_found"), True)

    title = result[page].get("title")
    link = result[page].get("link")
    thumbnail = result[page].get("image")
    _type = result[page].get("type")
    developer = result[page].get("developer")
    rating = result[page]["rating"]
    msg = langs("cq_an1").format(title, developer, rating.get("value", "-"), rating.get("percentage", "-"), _type)
    buttons = []
    nav_buttons = []
    buttons.append([(langs("btn_link_web"), link, "url")])
    if page > 0:
        nav_buttons.append((langs("btn_play_prev"), f"apkinfocb_{page - 1}_{uniq}"))
    if page < total_result - 1:
        nav_buttons.append((langs("btn_play_next"), f"apkinfocb_{page + 1}_{uniq}"))
    if nav_buttons:
        buttons.append(nav_buttons)
    reply_markup = ikb(buttons)
    await callback_query.edit_message_media(
        media=InputMediaPhoto(media=thumbnail, caption=msg), reply_markup=reply_markup
    )


async def moddycb(_, callback_query, langs):
    if not callback_query.from_user:
        return await callback_query.answer()
    if callback_query.from_user.id not in ctx.session.get_list():
        return await callback_query.answer(langs("dont_click_not_member").format(ctx.bot.me.username), True)
    data = callback_query.data.split("_")
    page = int(data[1])
    uniq = str(data[2])
    result = ctx.state.get(uniq, uniq)
    if not result:
        await callback_query.answer(langs("cbdata_not_found"), True)
        return
    total_result = len(result)
    if page < 0 or page >= total_result:
        await callback_query.answer(langs("cbdata_not_found"), True)
        return
    title = result[page].get("title")
    link = result[page].get("link")
    thumbnail = result[page].get("icon")
    genre = result[page].get("genre")
    rating = result[page]["rating"]
    msg = langs("cq_moddy").format(title, rating.get("value", "-"), rating.get("percentage", "-"), genre)
    buttons = []
    nav_buttons = []
    buttons.append([(langs("btn_link_web"), link, "url")])
    if page > 0:
        nav_buttons.append((langs("btn_play_prev"), f"moddycb_{page - 1}_{uniq}"))
    if page < total_result - 1:
        nav_buttons.append((langs("btn_play_next"), f"moddycb_{page + 1}_{uniq}"))
    if nav_buttons:
        buttons.append(nav_buttons)
    reply_markup = ikb(buttons)
    await callback_query.edit_message_media(
        media=InputMediaPhoto(media=thumbnail, caption=msg), reply_markup=reply_markup
    )


async def viewgempa(_, callback, langs):
    if not callback.from_user:
        return await callback.answer()
    if callback.from_user.id not in ctx.session.get_list():
        return await callback.answer(langs("dont_click_not_member").format(ctx.bot.me.username), True)
    _, page, uniq = callback.data.split("_")
    page = int(page)

    data_result = ctx.state.get(uniq, uniq)
    if not data_result:
        return await callback.answer(langs("cbdata_not_found"), True)

    gempa_list = data_result.get("terkini", {}).get("Infogempa", {}).get("gempa", [])
    if not gempa_list:
        return await callback.answer(langs("cbdata_not_found"), True)

    per_page = 5
    start = page * per_page
    end = start + per_page
    sliced = gempa_list[start:end]

    buttons = []
    for idx, item in enumerate(sliced):
        judul = f"{item['Tanggal']} {item['Magnitude']} M - {item['Wilayah'][:20]}"
        callback_data = f"nxtbmkg_{uniq}_{start + idx}"
        buttons.append([("⬇️ " + judul, callback_data)])

    total_pages = (len(gempa_list) + per_page - 1) // per_page
    nav_buttons = [(str(i + 1), f"viewgempa_{i}_{uniq}") for i in range(total_pages)]
    buttons.append(nav_buttons)

    await callback.edit_message_text(
        langs("cq_gempa").format(start + 1, min(end, len(gempa_list)), len(gempa_list)),
        reply_markup=ikb(buttons),
    )


async def nxtbmkg(client, callback, langs):
    if not callback.from_user:
        return await callback.answer()
    if callback.from_user.id not in ctx.session.get_list():
        return await callback.answer(langs("dont_click_not_member").format(ctx.bot.me.username), True)
    _, uniq, idx = callback.data.split("_")
    idx = int(idx)

    data_result = ctx.state.get(uniq, uniq)
    if not data_result:
        return await callback.answer(langs("cbdata_not_found"), True)

    gempa_list = data_result.get("terkini", {}).get("Infogempa", {}).get("gempa", [])
    if idx >= len(gempa_list):
        return await callback.answer(langs("cbdata_not_found"), True)

    gempa = gempa_list[idx]

    msg = langs("cq_gempa_2").format(
        gempa.get("Wilayah"),
        gempa.get("Tanggal"),
        gempa.get("Jam"),
        gempa.get("Magnitude"),
        gempa.get("Kedalaman"),
        gempa.get("Coordinates"),
        gempa.get("Potensi"),
        gempa.get("Dirasakan"),
    )
    per_page = 5
    start = idx * per_page
    end = start + per_page
    sliced = gempa_list[start:end]

    buttons = []
    for idx, item in enumerate(sliced):
        judul = f"{item['Tanggal']} {item['Magnitude']} M - {item['Wilayah'][:20]}"
        callback_data = f"nxtbmkg_{uniq}_{start + idx}"
        buttons.append([("⬇️ " + judul, callback_data)])

    total_pages = (len(gempa_list) + per_page - 1) // per_page
    nav_buttons = [(str(i + 1), f"viewgempa_{i}_{uniq}") for i in range(total_pages)]
    buttons.append(nav_buttons)
    try:
        return await callback.edit_message_text(msg, reply_markup=ikb(buttons))
    except MessageNotModified:
        return await callback.answer()
    except Exception as err:
        logger.error(traceback.format_exc())
        return await callback.answer(langs("cberror").format(client.gagal, str(err)), True)


async def selected_topic(client, callback_query, langs):
    if not callback_query.from_user:
        return await callback_query.answer()

    data = callback_query.data.split("_")

    if len(data) != 3:
        return await callback_query.answer(langs("cbdata_not_found"), True)

    try:
        _, uniq, topic_num = data

        topics_data = ctx.state.get(f"topics_{uniq}", "topics_data")
        if not topics_data:
            return await callback_query.answer(langs("cbdata_not_found"), True)

        if topic_num not in topics_data["topics"]:
            return await callback_query.answer(langs("cbdata_not_found"), True)

        topic_info = topics_data["topics"][topic_num]
        chat_id = topics_data["chat_id"]
        client_id = topics_data["client_id"]
        sudo_users = await ctx.db.get_list_from_var(client_id, "SUDOERS")
        if callback_query.from_user.id not in sudo_users and callback_query.from_user.id != client_id:
            return await callback_query.answer(langs("dont_click_not_member").format(client.me.username), True)

        client_instance = ctx.session.get_session(client_id)
        if not client_instance:
            return await callback_query.answer(langs("cbdata_not_found"), True)

        topic_id = topic_info["gaul"]
        topic_title = topic_info["title"]

        db_key = f"topic_{client_id}_{chat_id}"
        await ctx.db.set_var(
            client_id,
            db_key,
            {
                "topic_id": topic_id,
                "topic_title": topic_title,
            },
        )

        try:
            await callback_query.edit_message_text(langs("cq_set_topic").format(chat_id, topic_title, topic_id))
        except Exception as e:
            return await callback_query.answer(langs("cberror").format(client.gagal, str(e)), True)

        ctx.state.delete(f"topics_{uniq}", "topics_data")

        ctx.state.delete(uniq, "chose_topic")

        return await callback_query.answer(langs("cq_topic_title").format(topic_title), True)

    except Exception as e:
        logger.error(f"Error in selected_topic: {traceback.format_exc()}")
        return await callback_query.answer(langs("cberror").format(client.gagal, str(e)), True)


async def callback_streamings(_, callback_query, langs):
    _, uniqs, cmd = callback_query.data.split()
    command = str(cmd)
    uniq = str(uniqs)
    data_player = ctx.state.get(uniq, uniq)
    if not data_player:
        return await callback_query.answer(langs("cbdata_not_found"), True)
    user_id = int(data_player["clientid"])
    chat_id = int(data_player["chat_id"])
    videoid = str(data_player["vidid"])
    group_calls = ctx.stream_manager.get_active_call(chat_id, user_id)
    if not group_calls:
        return await callback_query.answer(langs("cbdata_not_found"), True)
    sudo_users = await ctx.db.get_list_from_var(user_id, "SUDOERS")
    click = callback_query.from_user.id if callback_query.from_user else callback_query.sender_chat.id
    if click not in sudo_users and click != user_id:
        return await callback_query.answer(langs("dont_click_not_member").format(ctx.bot.me.username), True)
    client = ctx.session.get_session(user_id)
    if not client:
        return await callback_query.answer(langs("cbdata_not_found"), True)
    if command == "control":
        try:
            buttons = ikb(
                [
                    [
                        (langs("btn_pause"), f"streaming_ctrl {uniq} pause"),
                        (langs("btn_skip"), f"streaming_ctrl {uniq} skip"),
                    ],
                    [
                        (langs("btn_stop"), f"streaming_ctrl {uniq} stop"),
                        (langs("btn_resume"), f"streaming_ctrl {uniq} resume"),
                    ],
                    [(langs("btn_back"), f"streaming_ctrl {uniq} main")],
                ]
            )
            return await callback_query.edit_message_reply_markup(reply_markup=buttons)

        except Exception as er:
            return await callback_query.answer(langs("cberror").format(client.gagal, str(er)), True)
    elif command == "main":
        try:
            buttons = ikb(
                [
                    [
                        (langs("btn_addplaylist"), f"streaming_ctrl {uniq} tolist:{videoid}"),
                        (langs("btn_delplaylist"), f"streaming_ctrl {uniq} delist:{videoid}"),
                    ],
                    [(langs("btn_ctrl_stream"), f"streaming_ctrl {uniq} control")],
                    [(langs("btn_close"), f"close inline_streaming {uniq}")],
                ]
            )
            return await callback_query.edit_message_reply_markup(reply_markup=buttons)

        except Exception as er:
            return await callback_query.answer(langs("cberror").format(client.gagal, str(er)), True)

    elif command == "pause":
        await client.group_call.pause(chat_id)
        return await callback_query.answer(langs("cq_stream_pause"), True)
    elif command == "resume":
        await client.group_call.resume(chat_id)
        return await callback_query.answer(langs("cq_stream_resume"), True)
    elif command == "stop":
        await client.group_call.leave_call(chat_id)
        ctx.stream_manager.clear_queue(chat_id, client.me.id)
        ctx.stream_manager.remove_active_call(chat_id, client.me.id)
        return await callback_query.answer(langs("cq_stream_stop"), True)
    elif command == "skip":
        queue = ctx.stream_manager.get_queue(chat_id, client.me.id)
        if not queue or len(queue) <= 1:
            return await callback_query.answer(langs("cq_stream_noqueue"), True)
        c, m = group_calls
        return await skip_songs(c, m, chat_id, langs)
    elif command.startswith("tolist") or command.startswith("delist"):
        user_playlist = await ctx.db.get_var(user_id, "my_playlist") or []
        arg, videoid = command.split(":")
        if arg == "tolist":
            if videoid in user_playlist:
                return await callback_query.answer(langs("cq_stream_is_addplst"), True)
            user_playlist.append(videoid)
            await ctx.db.set_var(user_id, "my_playlist", user_playlist)
            return await callback_query.answer(langs("cq_stream_addplst"), True)
        elif arg == "delist":
            if videoid not in user_playlist:
                return await callback_query.answer(langs("cq_stream_noplst"), True)
            user_playlist.remove(videoid)
            await ctx.db.set_var(user_id, "my_playlist", user_playlist)
            return await callback_query.answer(langs("cq_stream_delplst"), True)


async def process_yt_download(client, callback, video_id, query_type, langs, spotify=False):
    buttons = []
    await callback.edit_message_text(
        langs("download_pmbot"),
    )
    progress_bar = TelegramProgressBar(client, callback, langs("preparing"))
    try:
        if spotify:
            audio_only = True
        else:
            audio_only = query_type == "audio"
        result_data = await ctx.downloader_manager.download(
            video_id, audio_only=audio_only, progress_callback=progress_bar.update
        )
        file_path = result_data.downloaded_path
        thumb_path = result_data.thumbnail_path
        if not file_path or not os.path.exists(file_path):
            return await callback.edit_message_text(langs("file_not_found").format(client.gagal))
        dur = int(getattr(result_data, "duration", 0))
        durs = timedelta(seconds=dur)
        total_seconds = int(durs.total_seconds())
        minutes = total_seconds // 60
        seconds = total_seconds % 60
        duration = f"{minutes}:{seconds:02d}"
        caption_text = langs("download_file_info").format(
            "Audio" if audio_only else "Video", result_data.title, duration, client.me.mention
        )
        search_cmd = "yt" if not spotify else "spot"
        buttons.append([(langs("btn_search_inline"), f"{search_cmd} ", "switch_inline_query_current_chat")])
        markup = ikb(buttons)
        if audio_only:
            media = InputMediaAudio(
                media=file_path, title=result_data.title, caption=caption_text, duration=dur, thumb=thumb_path
            )
        else:
            media = InputMediaVideo(media=file_path, caption=caption_text, duration=dur, thumb=thumb_path)
        await callback.edit_message_media(
            media=media,
            reply_markup=markup,
        )
        if os.path.exists(file_path):
            os.remove(file_path)
        return
    except Exception as e:
        logger.error(traceback.format_exc())
        return await callback.edit_message_text(langs("error").format(client.gagal, str(e)))


async def hyt_download(client, callback_query, langs):
    data = callback_query.data.split("_")
    command = str(data[0])
    query = str(data[1])
    video_id = "_".join(data[2:])
    spotify = True if command == "spot" else False
    return await process_yt_download(client, callback_query, video_id, query, langs, spotify=spotify)


async def callback_msplayer(client, callback, langs):
    _, cmd, uniq = callback.data.split()
    if uniq.startswith("playlist_"):
        return await callback_playlist(client, callback, cmd, uniq, langs)
    data_player = ctx.state.get(uniq, uniq)
    if not data_player:
        return await callback.answer(langs("cbdata_not_found"), True)
    clieint_id = int(data_player["clientid"])
    sudo_users = await ctx.db.get_list_from_var(clieint_id, "SUDOERS")
    if callback.from_user.id not in sudo_users and callback.from_user.id != clieint_id:
        return await callback.answer(langs("dont_click_not_member").format(client.me.username), True)
    search_result = ctx.state.get(uniq, "search_player_results")
    userbot = ctx.session.get_session(clieint_id)
    if not userbot:
        return await callback.answer("Userbot is not available", True)
    chat_id = int(data_player["chat_id"])
    idm = data_player["idm"]
    key_user = f"{clieint_id}{chat_id}"
    data_fdelete = ctx.state.get(key_user, "streaming_inline_delete")

    if not search_result:
        return await callback.answer(langs("cbdata_not_found"), True)

    if cmd in ["next", "prev"]:
        current_index = ctx.state.get(uniq, "current_index", 0)

        if cmd == "next":
            if current_index + 1 >= len(search_result):
                return await callback.answer(langs("cq_no_result"), True)
            new_index = current_index + 1
        else:
            if current_index - 1 < 0:
                return await callback.answer(langs("cq_first_result"), True)
            new_index = current_index - 1

        ctx.state.set(uniq, "current_index", new_index)

        yt_search = search_result[new_index]
        title = yt_search.title
        thumbs = f"https://i.ytimg.com/vi/{yt_search.id}/hqdefault.jpg"
        durs = timedelta(seconds=yt_search.duration)
        total_seconds = int(durs.total_seconds())
        minutes = total_seconds // 60
        seconds = total_seconds % 60
        duration = f"{minutes}:{seconds:02d}"
        msg = langs("cq_msplayer").format(title, duration, new_index + 1, len(search_result))
        buttons = []
        buttons.append(
            [
                (langs("btn_play_audio"), f"msplay audio {uniq}"),
                (langs("btn_play_video"), f"msplay video {uniq}"),
            ]
        )
        nav_buttons = []
        if new_index > 0:
            nav_buttons.append(("❮", f"msplay prev {uniq}"))

        nav_buttons.append(("🗑", f"close inline_player {uniq}"))

        if new_index + 1 < len(search_result):
            nav_buttons.append(("❯", f"msplay next {uniq}"))

        buttons.append(nav_buttons)
        try:
            return await callback.edit_message_media(
                media=InputMediaPhoto(media=thumbs, caption=msg),
                reply_markup=ikb(buttons),
            )
        except WebpageMediaEmpty:
            return await callback.edit_message_media(
                media=InputMediaPhoto(media=URL_LOGO, caption=msg),
                reply_markup=ikb(buttons),
            )

    elif cmd in ["audio", "video"]:
        await callback.edit_message_text(langs("proses_msg").format(client.proses))
        request_by = data_player["request_by"]
        current_index = ctx.state.get(uniq, "current_index", 0)
        yt_search = search_result[current_index]

        message = next((obj for obj in get_objects() if id(obj) == int(idm)), None)
        _type = (await userbot.get_chat(chat_id)).type
        mode = "Group" if _type in [enums.ChatType.GROUP, enums.ChatType.SUPERGROUP] else "Channel"

        type_media = cmd.capitalize()
        audio_original = media_link = yt_search.url
        media_title = getattr(yt_search, "title", "Unknown Title")
        uploade_r = getattr(yt_search, "channel", "Unknown Channel")
        dur = getattr(yt_search, "duration", 0)
        durs = timedelta(seconds=dur)
        total_seconds = int(durs.total_seconds())
        minutes = total_seconds // 60
        seconds = total_seconds % 60
        duration = f"{minutes}:{seconds:02d}"
        thumbs = f"https://i.ytimg.com/vi/{yt_search.id}/hqdefault.jpg"
        views = getattr(yt_search, "view_count", 0)
        views = format_views(views)
        vidid = getattr(yt_search, "gaul", uniq)
        data_player["vidid"] = vidid
        ctx.state.set(uniq, uniq, data_player)

        data = {
            "title": media_title,
            "duration": dur,
            "thumbnail": thumbs,
            "views": views,
            "channel": uploade_r,
        }
        ctx.state.set(userbot.me.id, "GEN_THUMB", data)
        thumb_media = await gen_qthumb(userbot, vidid)

        title = f"<a href='{media_link}'>{media_title}</a>"
        f_info = {
            "song_name": media_title,
            "file_name": audio_original,
            "singer": uploade_r,
            "dur": dur,
            "url": media_link,
            "thumb": thumb_media,
            "mode": mode,
            "media_type": type_media,
            "uniq": uniq,
            "request_by": request_by,
        }

        group_calls = ctx.stream_manager.get_active_call(chat_id, userbot.me.id)
        is_thumb = os.path.exists(thumb_media)
        sended = await client.send_photo(LOG_BACKUP, thumb_media)
        buttons = ikb(
            [
                [
                    (langs("btn_addplaylist"), f"streaming_ctrl {uniq} tolist:{vidid}"),
                    (langs("btn_delplaylist"), f"streaming_ctrl {uniq} delist:{vidid}"),
                ],
                [(langs("btn_ctrl_stream"), f"streaming_ctrl {uniq} control")],
                [(langs("btn_close"), f"close inline_streaming {uniq}")],
            ]
        )

        if not group_calls:
            try:

                chatids = int(data_fdelete["chat_id"])
                msgid = int(data_fdelete["message_id"])
                await ctx.task_manager.create_task(
                    auto_delete_message(userbot, chatids, msgid, delay=total_seconds), name=f"autodelete_{msgid}"
                )
                streaming = await ctx.stream_manager.run_stream(audio_original, type_media)
                await userbot.group_call.play(chat_id, streaming)
                ctx.stream_manager.add_active_call(chat_id, userbot.me.id, userbot, message)
                ctx.stream_manager.add_to_queue(chat_id, userbot.me.id, f_info)

                msg = langs("cq_msplyer_play").format(mode, type_media, title, duration, request_by)

                if is_thumb:
                    await ctx.task_manager.create_task(
                        ctx.stream_manager._clean_local_file(thumb_media), name=f"cleanup_{thumb_media}"
                    )
                await ctx.task_manager.create_task(client.delete_cache(sended), name=f"delete_{sended.id}")
                await callback.edit_message_media(
                    media=InputMediaPhoto(media=sended.photo.file_id, caption=msg),
                    reply_markup=buttons,
                )
            except Exception as e:
                logger.info(traceback.format_exc())
                return await callback.edit_message_text(langs("error").format(client.gagal, str(e)))
        else:
            buttons2 = ikb([[(langs("btn_close"), f"close inline_player {uniq}")]])
            ctx.stream_manager.add_to_queue(chat_id, userbot.me.id, f_info)
            data = ctx.stream_manager.get_queue(chat_id, userbot.me.id)
            return await callback.edit_message_text(
                langs("cq_add_queue").format(len(data), title, type_media),
                reply_markup=buttons2,
            )


async def callback_noop(client, callback, langs):
    return await callback.answer()


async def callback_playlist(client, callback, cmd, uniq, langs):
    data_player = ctx.state.get(uniq, uniq)
    clieint_id = int(data_player["clientid"])
    sudo_users = await ctx.db.get_list_from_var(clieint_id, "SUDOERS")
    if callback.from_user.id not in sudo_users and callback.from_user.id != clieint_id:
        return await callback.answer(langs("dont_click_not_member").format(client.me.username), True)
    song_list = await ctx.db.get_var(clieint_id, "my_playlist")
    yt_search = await ctx.stream_manager._track(song_list[0])
    userbot = ctx.session.get_session(clieint_id)
    chat_id = int(data_player["chat_id"])
    idm = data_player["idm"]
    key_user = f"{clieint_id}{chat_id}"
    data_fdelete = ctx.state.get(key_user, "streaming_inline_delete")
    await callback.edit_message_text(langs("proses_msg").format(client.proses))
    request_by = data_player["request_by"]
    message = next((obj for obj in get_objects() if id(obj) == int(idm)), None)
    _type = (await userbot.get_chat(chat_id)).type
    mode = langs("group") if _type in [enums.ChatType.GROUP, enums.ChatType.SUPERGROUP] else langs("channel")

    type_media = cmd.capitalize()
    audio_original = yt_search["link"]
    logger.info(f"Url playlist 1 song: {audio_original}")
    media_title = yt_search["title"]
    uploade_r = yt_search["channel"]
    dur = yt_search["duration_min"]
    durs = timedelta(seconds=dur)
    total_seconds = int(durs.total_seconds())
    minutes = total_seconds // 60
    seconds = total_seconds % 60
    duration = f"{minutes}:{seconds:02d}"
    thumbs = yt_search["thumb"]
    views = yt_search["view_count"]
    vidid = yt_search["vidid"]
    data_player["vidid"] = vidid
    ctx.state.set(uniq, uniq, data_player)
    data = {
        "title": media_title,
        "duration": dur,
        "thumbnail": thumbs,
        "views": views,
        "channel": uploade_r,
    }
    ctx.state.set(userbot.me.id, "GEN_THUMB", data)
    thumb_media = await gen_qthumb(userbot, vidid)

    title = f"<a href='{audio_original}'>{media_title}</a>"
    is_thumb = os.path.exists(thumb_media)
    sended = await client.send_photo(LOG_BACKUP, thumb_media)
    buttons = ikb(
        [
            [
                (langs("btn_addplaylist"), f"streaming_ctrl {uniq} tolist:{vidid}"),
                (langs("btn_delplaylist"), f"streaming_ctrl {uniq} delist:{vidid}"),
            ],
            [(langs("btn_ctrl_stream"), f"streaming_ctrl {uniq} control")],
            [(langs("btn_close"), f"close inline_streaming {uniq}")],
        ]
    )
    f_info = {
        "song_name": media_title,
        "file_name": audio_original,
        "singer": uploade_r,
        "dur": dur,
        "url": audio_original,
        "thumb": thumb_media,
        "mode": mode,
        "media_type": type_media,
        "uniq": uniq,
        "request_by": request_by,
    }
    try:
        chatids = int(data_fdelete["chat_id"])
        msgid = int(data_fdelete["message_id"])
        await ctx.task_manager.create_task(
            auto_delete_message(userbot, chatids, msgid, delay=total_seconds),
            name=f"autodelete_{msgid}",
        )
        streaming = await ctx.stream_manager.run_stream(audio_original, type_media)
        await userbot.group_call.play(chat_id, streaming)
        ctx.stream_manager.add_active_call(chat_id, userbot.me.id, userbot, message)
        ctx.stream_manager.add_to_queue(chat_id, userbot.me.id, f_info)
        msg = langs("cq_msplyer_play").format(mode, type_media, title, duration, request_by)

        if is_thumb:
            await ctx.task_manager.create_task(
                ctx.stream_manager._clean_local_file(thumb_media), name=f"cleanup_{thumb_media}"
            )
        await ctx.task_manager.create_task(client.delete_cache(sended), name=f"deleted_{sended.id}")
        await callback.edit_message_media(
            media=InputMediaPhoto(media=sended.photo.file_id, caption=msg),
            reply_markup=buttons,
        )
    except Exception as e:
        logger.info(traceback.format_exc())
        return await callback.edit_message_text(langs("error").format(client.gagal, str(e)))

    async def process_remaining_songs():
        try:
            await asyncio.sleep(3)
            success_count = 0
            failed_count = 0

            for i, media in enumerate(song_list[1:], 1):
                try:
                    logger.info(f"Searching track {i}: {media}")

                    yt_search = await ctx.stream_manager._track(media)
                    if yt_search:
                        track_title = yt_search["title"]
                        track_duration = yt_search["duration_min"]
                        track_channel = yt_search["channel"]
                        track_views = yt_search["view_count"]
                        track_vidid = yt_search["vidid"]
                        logger.info(f"Found: {track_title}")
                        thumb_url = yt_search["thumb"]
                        processed_thumb = await process_queue_thumbnail(
                            track_vidid,
                            track_title,
                            track_duration,
                            thumb_url,
                            track_channel,
                            track_views,
                        )

                        audio_original = yt_search["link"]
                        logger.info(f"Url playlist {i} song: {audio_original}")

                        f_info = {
                            "song_name": track_title,
                            "file_name": audio_original,
                            "singer": track_channel,
                            "dur": track_duration,
                            "url": audio_original,
                            "thumb": processed_thumb,
                            "mode": mode,
                            "media_type": type_media,
                            "uniq": uniq,
                            "request_by": request_by,
                        }
                        ctx.stream_manager.add_to_queue(chat_id, userbot.me.id, f_info)
                        success_count += 1
                    else:
                        logger.warning(f"Track not found: {media}")
                        failed_count += 1

                    await asyncio.sleep(0.8)

                except Exception as e:
                    logger.error(f"Error processing song {media}: {str(e)}")
                    failed_count += 1
                    continue

            report_msg = langs("cq_add_len_queue").format(client.sukses, success_count)

            if failed_count > 0:
                report_msg += langs("error").format(client.gagal, failed_count)
            await userbot.send_message(chat_id, report_msg)

        except Exception as e:
            logger.error(f"Error processing playlist: {str(e)}")
            await userbot.send_message(chat_id, langs("error").format(client.gagal, str(e)))

    await ctx.task_manager.create_task(process_remaining_songs(), name=f"addsongs_{userbot.me.id}")


async def eval_callback(client, callback_query, langs):
    if not callback_query.from_user:
        return
    user_id = callback_query.from_user.id
    cmd, uniqid = callback_query.data.split(":")
    data_inline = ctx.state.get(f"eval {uniqid}", f"eval {uniqid}")
    if not data_inline:
        return await callback_query.answer(langs("cbdata_not_found").format(client.gagal), True)

    client_id = int(data_inline["me"])
    sudo_users = await ctx.db.get_list_from_var(client_id, "SUDOERS")

    if user_id not in sudo_users and user_id not in KYNAN and user_id != client_id:
        return await callback_query.answer(langs("dont_click_not_member").format(client.me.username), True)
    userbot = ctx.session.get_session(client_id)
    if not userbot:
        return await callback_query.answer("Userbot is dead!!", True)
    unpacked_data = unpackInlineMessage(callback_query.inline_message_id)
    message_id = unpacked_data["message_id"]
    chat_id = unpacked_data["chat_id"]
    if cmd == "deleval":
        return await userbot.delete_messages(chat_id, message_id)
    elif cmd == "execeval":
        # await callback_query.answer()
        buttons = ikb([[(">_", user_id, "user_id")]])
        await callback_query.edit_message_text("<code>...</code>", reply_markup=buttons)
        try:
            from .update_command import _run_inline_eval

            code = await userbot.listen(user_id=user_id, filters=filters.text, timeout=120)
            return await _run_inline_eval(client, code.text, callback_query, uniqid, langs)
        except ListenerTimeout:
            buttons = ikb([[("exec", f"execeval:{uniqid}"), ("🗑 del", f"deleval:{uniqid}")]])
            return await callback_query.edit_message_text("**Listener timeout.**", reply_markup=buttons)


async def youtube_chosen_callback(client, chosen_result, langs):
    from .inline_command import format_duration

    result_id = chosen_result.result_id

    video_data = ctx.state.get(result_id, result_id)
    if not video_data:
        return await chosen_result.edit_message_text("❌ Data not found or expired")

    video_id = video_data["id"]
    title = video_data["title"]
    channel = video_data["channel"]
    duration = format_duration(video_data["duration"])
    views = format_views(video_data["views"])
    url = video_data["url"]
    query = video_data["query"]
    index = video_data["index"]

    caption = f"""
🎬 **{title}**

**Channel:** {channel}
**Duration:** {duration}
**Views:** {views}
**Index:** {index + 1}/10

**Query:** `{query}`
"""

    buttons = ikb(
        [
            [(langs("inline_yt_search")["btn_watch"], url, "url")],
            [
                (langs("inline_yt_search")["btn_dl_vid"], f"dlyt_video_{video_id}"),
                (langs("inline_yt_search")["btn_dl_aud"], f"dlyt_audio_{video_id}"),
            ],
            [(langs("btn_search_inline"), f"yt {query}", "switch_inline_query_current_chat")],
        ]
    )

    try:
        await chosen_result.edit_message_media(
            InputMediaPhoto(f"https://i.ytimg.com/vi/{video_id}/maxresdefault.jpg", caption=caption),
            reply_markup=buttons,
        )
    except Exception:
        await chosen_result.edit_message_media(
            InputMediaPhoto(f"https://i.ytimg.com/vi/{video_id}/hqdefault.jpg", caption=caption), reply_markup=buttons
        )
