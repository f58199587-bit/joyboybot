# Jepara Advance

import re
import traceback
import uuid

from pyrogram.helpers import ikb
from pyrogram.types import (
    InlineQueryResultArticle,
    InputTextMessageContent,
)

from src.config import ctx
from src.helpers import ButtonUtils, Tools, animate_proses, unpackInlineMessage
from src.logs import logger

streamtv_session = {}

M3U_SOURCES = {
    "all": {"label": "🌐 Semua Channel", "url": "https://iptv-org.github.io/iptv/index.m3u"},
    "countries": {
        "label": "🌍 Negara",
        "children": {
            "id": ("🇮🇩 Indonesia", "https://iptv-org.github.io/iptv/countries/id.m3u"),
            "jp": ("🇯🇵 Jepang", "https://iptv-org.github.io/iptv/countries/jp.m3u"),
            "kr": ("🇰🇷 Korea", "https://iptv-org.github.io/iptv/countries/kr.m3u"),
            "cn": ("🇨🇳 China", "https://iptv-org.github.io/iptv/countries/cn.m3u"),
        },
    },
    "languages": {
        "label": "🗣 Bahasa",
        "children": {
            "ind": ("🇮🇩 Indonesia", "https://iptv-org.github.io/iptv/languages/ind.m3u"),
            "jpn": ("🇯🇵 Jepang", "https://iptv-org.github.io/iptv/languages/jpn.m3u"),
            "kor": ("🇰🇷 Korea", "https://iptv-org.github.io/iptv/languages/kor.m3u"),
            "cmn": ("🇨🇳 Mandarin", "https://iptv-org.github.io/iptv/languages/cmn.m3u"),
        },
    },
    "categories": {
        "label": "📂 Kategori",
        "children": {
            "animation": ("🎌 Anime / Animasi", "https://iptv-org.github.io/iptv/categories/animation.m3u"),
            "movies": ("🎬 Film", "https://iptv-org.github.io/iptv/categories/movies.m3u"),
            "series": ("📺 Series / Drama", "https://iptv-org.github.io/iptv/categories/series.m3u"),
            "entertainment": ("🎭 Hiburan", "https://iptv-org.github.io/iptv/categories/entertainment.m3u"),
        },
    },
    "regions": {
        "label": "🌏 Region",
        "children": {
            "asia": ("🌏 Asia", "https://iptv-org.github.io/iptv/regions/asia.m3u"),
            "europe": ("🌍 Europe", "https://iptv-org.github.io/iptv/regions/europe.m3u"),
        },
    },
}


async def fetch_m3u_channels(url):
    channels = []

    resp = await Tools.fetch.get(url)
    if resp.status_code != 200:
        return None
    text = resp.text

    lines = text.splitlines()
    current_name = None

    for line in lines:
        line = line.strip()
        if not line:
            continue

        if line.startswith("#EXTINF:"):
            name_match = re.search(r",([^,]+)$", line)
            if name_match:
                current_name = name_match.group(1).strip().upper()
            else:
                parts = line.split(",")
                if len(parts) > 1:
                    current_name = parts[-1].strip().upper()

        elif not line.startswith("#") and current_name:
            if line.startswith("http"):
                channels.append({"name": current_name, "url": line, "id": str(uuid.uuid4().hex[:8])})
                current_name = None

    channels.sort(key=lambda x: x["name"])
    return channels


async def streamtv_cmd(client, message, langs):
    proses = await animate_proses(message, client.proses, langs)
    args = message.command

    if len(args) > 1 and args[1].lower() == "off":
        try:
            await client.group_call.leave_call(message.chat.id)
            return await proses.edit(f"{client.sukses} **TV dimatikan.**")
        except Exception as e:
            return await proses.edit(langs("error").format(client.gagal, str(e)))

    session_id = uuid.uuid4().hex[:8]

    streamtv_session[session_id] = {
        "ubot_id": client.me.id,
        "requester_id": message.from_user.id if message.from_user else client.me.id,
        "channels": [],
        "current_url": None,
        "history": [],
    }

    try:
        bot_username = ctx.bot.me.username
        callback_data = f"tv_menu {session_id}"
        inline = await ButtonUtils.send_inline_bot_result(message, message.chat.id, bot_username, callback_data)
        if inline:
            return await proses.delete()
    except Exception as e:
        return await proses.edit(langs("error").format(client.gagal, str(e)))


async def inline_streamtv(answers, inline_query, _):
    session_id = inline_query.query.split()[1]
    buttons = []
    buttons.append([(M3U_SOURCES["all"]["label"], f"tv_src_{session_id}_all")])
    row = []
    for key, value in M3U_SOURCES.items():
        if key == "all":
            continue
        row.append((value["label"], f"tv_src_{session_id}_{key}"))
        if len(row) == 2:
            buttons.append(row)
            row = []
    if row:
        buttons.append(row)

    buttons.append([("🗑", f"close tv_menu {session_id}")])
    text = "📺 **TV Streamer**\nSilakan pilih kategori sumber:"
    keyboard = ikb(buttons)
    answers.append(
        InlineQueryResultArticle(
            title="📺 TV Channels List",
            input_message_content=InputTextMessageContent(text),
            reply_markup=keyboard,
        )
    )

    return answers


async def callback_tv_play(client, callback, langs):
    from pytgcalls.types import Browsers, MediaStream
    from pytgcalls.types.stream import AudioQuality, VideoQuality

    data = callback.data
    parts = data.split("_")
    action = parts[1]
    session_id = parts[2]
    unpacked_data = unpackInlineMessage(callback.inline_message_id)
    data_stream = streamtv_session.get(session_id)
    chat_id = unpacked_data["chat_id"]
    unpacked_data["message_id"]
    if not data_stream:
        return await callback.answer(langs("cbdata_not_found").format(client.gagal), True)

    client_id = int(data_stream["ubot_id"])
    sudo_users = await ctx.db.get_list_from_var(client_id, "SUDOERS")

    if callback.from_user.id not in sudo_users and callback.from_user.id != client_id:
        return await callback.answer(langs("dont_click_not_member").format(client.me.username), True)

    userbot = ctx.session.get_session(client_id)
    if not userbot:
        return await callback.answer("Userbot is dead!!", True)
    if action == "src":
        key = parts[3]
        source = M3U_SOURCES.get(key)

        if not source:
            return await callback.answer("❌ Kategori tidak valid.", show_alert=True)

        if "children" in source:
            buttons = []
            row = []
            for sub_key, (label, url) in source["children"].items():
                row.append((label, f"tv_sub_{session_id}_{key}_{sub_key}"))
                if len(row) == 2:
                    buttons.append(row)
                    row = []
            if row:
                buttons.append(row)

            buttons.append([("🔙 Kembali", f"tv_back_{session_id}_main")])
            markup = ikb(buttons)
            return await callback.edit_message_text(
                f"📂 **{source['label']}**\nPilih sub-kategori:", reply_markup=markup
            )

        elif "url" in source:
            await callback.answer("🔄 Memuat saluran...")
            channels = await fetch_m3u_channels(source["url"])
            data_stream["channels"] = channels
            data_stream["current_url"] = source["url"]

            return await show_channels_page(client, callback, session_id, 0)

    elif action == "sub":
        parent_key = parts[3]
        child_key = parts[4]

        source = M3U_SOURCES.get(parent_key, {}).get("children", {}).get(child_key)
        if not source:
            return await callback.answer("❌ Sub-kategori tidak valid.", show_alert=True)

        url = source[1]
        await callback.answer(f"🔄 Memuat {source[0]}...")
        channels = await fetch_m3u_channels(url)
        data_stream["channels"] = channels
        data_stream["current_url"] = url

        return await show_channels_page(client, callback, session_id, 0)

    elif action == "page":
        page = int(parts[3])
        return await show_channels_page(client, callback, session_id, page)

    elif action == "back":
        target = parts[3]
        if target == "main":
            buttons = []
            buttons.append([(M3U_SOURCES["all"]["label"], f"tv_src_{session_id}_all")])
            row = []
            for key, value in M3U_SOURCES.items():
                if key == "all":
                    continue
                row.append((value["label"], f"tv_src_{session_id}_{key}"))
                if len(row) == 2:
                    buttons.append(row)
                    row = []
            if row:
                buttons.append(row)
            buttons.append([("🗑", f"close tv_menu {session_id}")])
            markup = ikb(buttons)
            return await callback.edit_message_text(
                "📺 **TV Streamer**\nSilakan pilih kategori sumber:", reply_markup=markup
            )
        elif target == "channels":
            return await show_channels_page(client, callback, session_id, 0)

    elif action == "play":
        ch_id = parts[3]
        channels = data_stream.get("channels", [])

        channel_index = next((i for i, c in enumerate(channels) if c["id"] == ch_id), -1)

        if channel_index == -1:
            return await callback.answer("❌ Info channel tidak ditemukan.", show_alert=True)

        data_stream["current_channel_index"] = channel_index
        channel_info = channels[channel_index]

        name = channel_info.get("name")
        stream_url = channel_info.get("url")

        await callback.edit_message_text(f"🔄 Mengambil stream {name}...")

        if not stream_url:
            return await callback.edit_message_text(
                f"❌ Gagal mendapatkan stream URL untuk **{name}**.",
                reply_markup=ikb([[("🔙 Kembali", f"tv_page_{session_id}_0")]]),
            )

        try:
            pytgcalls = userbot.group_call

            stream = MediaStream(
                media_path=stream_url,
                audio_parameters=AudioQuality.STUDIO,
                video_parameters=VideoQuality.HD_720p,
                headers={"User-Agent": Browsers().chrome_android},
            )

            await pytgcalls.play(chat_id, stream)

            return await update_player_menu(client, callback, session_id, name, stream_url, channel_index, channels)

        except Exception as e:
            logger.error(traceback.format_exc())
            return await callback.edit_message_text(
                f"❌ Error Player: {e}", reply_markup=ikb([[("🔙 Kembali", f"tv_page_{session_id}_0")]])
            )

    elif action == "ctrl":
        sub_action = parts[3]

        try:
            pytgcalls = userbot.group_call
            if sub_action == "pause":
                await pytgcalls.pause(chat_id)
                return await callback.answer("⏸ Stream dijeda", show_alert=True)

            elif sub_action == "resume":
                await pytgcalls.resume(chat_id)
                return await callback.answer("▶️ Stream dilanjutkan", show_alert=True)

            elif sub_action == "stop":
                await pytgcalls.leave_call(chat_id)
                return await callback.edit_message_text("✅ TV dimatikan.")

            elif sub_action == "mute":
                await pytgcalls.mute(chat_id)
                return await callback.answer("🔇 Stream dimute", show_alert=True)

            elif sub_action == "unmute":
                await pytgcalls.unmute(chat_id)
                return await callback.answer("🔊 Stream diunmute", show_alert=True)

        except Exception as e:
            logger.error(traceback.format_exc())
            return await callback.answer(f"Gagal: {e}", show_alert=True)


async def show_channels_page(client, callback, session_id, page):
    data_stream = streamtv_session.get(session_id)
    channels = data_stream.get("channels", [])

    if not channels:
        return await callback.edit_message_text(
            "❌ Tidak ada channel tersedia.", reply_markup=ikb([[("🔙 Kembali", f"tv_back_{session_id}_main")]])
        )

    ITEMS_PER_PAGE = 10
    total_channels = len(channels)
    total_pages = (total_channels + ITEMS_PER_PAGE - 1) // ITEMS_PER_PAGE

    start_index = page * ITEMS_PER_PAGE
    end_index = start_index + ITEMS_PER_PAGE
    current_channels = channels[start_index:end_index]

    text = f"📺 **Daftar Channel**\nTotal: {total_channels}\nHalaman {page + 1}/{total_pages}"

    buttons = []
    row = []
    for ch in current_channels:
        btn = (ch["name"], f"tv_play_{session_id}_{ch['id']}")
        row.append(btn)
        if len(row) == 2:
            buttons.append(row)
            row = []
    if row:
        buttons.append(row)

    nav_buttons = []
    if page > 0:
        nav_buttons.append(("⬅️ Prev", f"tv_page_{session_id}_{page-1}"))

    page_jump_buttons = []
    for i in range(total_pages):
        if i == 0 or i == total_pages - 1 or (page - 2 <= i <= page + 2):
            label = f"• {i+1} •" if i == page else str(i + 1)
            page_jump_buttons.append((label, f"tv_page_{session_id}_{i}"))

    if end_index < total_channels:
        nav_buttons.append(("Next ➡️", f"tv_page_{session_id}_{page+1}"))

    if nav_buttons:
        buttons.append(nav_buttons)

    if page_jump_buttons:
        page_rows = [page_jump_buttons[i : i + 8] for i in range(0, len(page_jump_buttons), 8)]
        for pr in page_rows:
            buttons.append(pr)

    buttons.append([("🔙 Menu Kategori", f"tv_back_{session_id}_main")])

    markup = ikb(buttons)
    return await callback.edit_message_text(text, reply_markup=markup)


async def update_player_menu(client, callback, session_id, name, stream_url, channel_index, channels):
    prev_index = (channel_index - 1) % len(channels)
    next_index = (channel_index + 1) % len(channels)

    prev_ch = channels[prev_index]
    next_ch = channels[next_index]

    text_playing = "**📺 SEKARANG DIPUTAR:**\n"
    text_playing += f'**<a href="{stream_url}">{name}</a>\n**'
    text_playing += f"**Channel:** {channel_index + 1}/{len(channels)}"

    buttons = [
        [
            ("⏪", f"tv_play_{session_id}_{prev_ch['id']}"),
            ("⏸ Pause", f"tv_ctrl_{session_id}_pause"),
            ("⏹ Stop", f"tv_ctrl_{session_id}_stop"),
            ("⏩", f"tv_play_{session_id}_{next_ch['id']}"),
        ]
    ]

    start_quick = max(0, channel_index - 2)
    end_quick = min(len(channels), channel_index + 3)

    if end_quick - start_quick < 5:
        if start_quick == 0:
            end_quick = min(len(channels), 5)
        elif end_quick == len(channels):
            start_quick = max(0, len(channels) - 5)

    quick_row_1 = []
    quick_row_2 = []

    for i in range(start_quick, end_quick):
        if i == channel_index:
            continue
        ch = channels[i]
        btn = (f"📺 {ch['name']}", f"tv_play_{session_id}_{ch['id']}")
        if len(quick_row_1) < 2:
            quick_row_1.append(btn)
        else:
            quick_row_2.append(btn)

    if quick_row_1:
        buttons.append(quick_row_1)
    if quick_row_2:
        buttons.append(quick_row_2)

    buttons.append(
        [
            ("🔊 Unmute", f"tv_ctrl_{session_id}_unmute"),
            ("🔇 Mute", f"tv_ctrl_{session_id}_mute"),
            ("▶️ Resume", f"tv_ctrl_{session_id}_resume"),
        ]
    )
    buttons.append([("📡 Channel List", f"tv_back_{session_id}_channels")])
    total_pages = (len(channels) + 10 - 1) // 10
    page_buttons = []
    current_page = channel_index // 10

    for i in range(total_pages):
        if i == 0 or i == total_pages - 1 or (current_page - 2 <= i <= current_page + 2):
            label = f"• {i+1} •" if i == current_page else str(i + 1)
            page_buttons.append((label, f"tv_page_{session_id}_{i}"))

    if page_buttons:
        page_rows = [page_buttons[i : i + 8] for i in range(0, len(page_buttons), 8)]
        for pr in page_rows:
            buttons.append(pr)
    buttons.append([("🗑", f"close tv_menu {session_id}")])
    markup = ikb(buttons)
    return await callback.edit_message_text(text_playing, reply_markup=markup)
