# Jepara Advance

import asyncio
import uuid

from pyrogram.helpers import ikb
from pyrogram.types import InlineQueryResultArticle, InputTextMessageContent

from src.config import ctx
from src.helpers import ButtonUtils, Tools, unpackInlineMessage

radio_session = {}


async def search_radio_garden(query_text):
    try:
        resp = await Tools.fetch.get("https://radio.garden/api/search", params={"q": query_text})
        data = resp.json()
        results = []
        for hit in data.get("hits", {}).get("hits", []):
            source = hit.get("_source", {})
            page = source.get("page", {})
            if source.get("type") == "place":
                results.append(
                    {
                        "name": page.get("title"),
                        "id": page.get("map"),
                        "is_place": True,
                    }
                )
            elif source.get("type") == "channel":
                results.append(
                    {
                        "name": page.get("title"),
                        "id": page.get("url", "").split("/")[-1],
                        "is_place": False,
                    }
                )

        sorted_results = sorted(results, key=lambda x: x["name"])
        return sorted_results[:98]
    except Exception:
        return []


async def radio_cmd_handler(client, message, langs):
    args = message.command
    if len(args) < 2:
        return await message.edit_or_reply(
            f"{client.gagal}**Usage:** <code>{message.prefix}radio [query]</code> or <code>{message.prefix}radio off</code>"
        )
    sub_cmd = args[1].lower()
    ubot_id = client.me.id
    bot_username = ctx.bot.me.username
    if sub_cmd == "off":
        try:
            pytgcalls = client.group_call
            await pytgcalls.leave_call(message.chat.id)
            return await message.edit_or_reply(
                f"{client.sukses}**Successfully Stopped!**\nRadio is turned off and exits voice chat."
            )
        except Exception as e:
            return await message.edit_or_reply(langs("error").format(client.gagal, str(e)))

    query_search = " ".join(args[1:])
    if query_search.lower() == "on":
        query_search = "Indonesia"

    session_id = uuid.uuid4().hex[:8]

    radio_session[session_id] = {"ubot_id": ubot_id, "requester_id": message.from_user.id, "query": query_search}

    try:
        query_data = f"radio_menu {session_id}"
        inline = await ButtonUtils.send_inline_bot_result(message, message.chat.id, bot_username, query_data)
        if inline:
            return await message.delete()
    except Exception as e:
        return await message.edit_or_reply(langs("error").format(client.gagal, str(e)))


async def radio_inline_handler(results, inline_query, langs):
    try:
        parts = inline_query.query.split()
        session_id = parts[1]

        session_data = radio_session.get(session_id)
        if not session_data:
            return
        query_text = session_data["query"]

        stations = await search_radio_garden(query_text)

        if not stations:
            results.append(
                InlineQueryResultArticle(
                    title="❌ Tidak ditemukan",
                    input_message_content=InputTextMessageContent(f"❌ Tidak ada hasil untuk: **{query_text}**"),
                )
            )
            return results

        session_data["last_results"] = stations

        text = f"🎙 **Radio Garden Search**\n\n🔍 **Pencarian:** `{query_text}`\n👇 Pilih stasiun untuk diputar:"

        buttons = []
        row = []
        for station in stations:
            prefix = "📍" if station["is_place"] else "📻"
            print(station["id"])
            btn = f"{prefix} {station['name']}", f"radioplay_{session_id}_{station['id']}"
            row.append(btn)
            if len(row) == 2:
                buttons.append(row)
                row = []
        if row:
            buttons.append(row)

        buttons.append([(langs("btn_close"), f"close radio_menu {session_id}")])
        markup = ikb(buttons)

        results.append(
            InlineQueryResultArticle(
                title=f"🔎 Radio: {query_text}",
                description=f"Ditemukan {len(stations)} stasiun",
                input_message_content=InputTextMessageContent(text),
                reply_markup=markup,
            )
        )
        return results
    except Exception:
        raise


async def radio_callback_handler(client, callback, langs):
    from pytgcalls.types import MediaStream
    from pytgcalls.types.stream import AudioQuality

    data = callback.data
    parts = data.split("_")
    session_id = parts[1]
    session_data = radio_session.get(session_id)
    if not session_data:
        return await callback.answer("❌ Sesi radio ini telah berakhir.", show_alert=True)

    ubot_id = int(session_data["ubot_id"])
    requester_id = session_data["requester_id"]
    query_text = session_data["query"]

    if callback.from_user.id != requester_id:
        return await callback.answer("⚠️ Tombol ini hanya untuk yang meminta!", show_alert=True)

    ubot_client = ctx.session.get_session(ubot_id)
    if not ubot_client:
        return await callback.answer("❌ Userbot tidak aktif.", show_alert=True)

    unpacked_data = unpackInlineMessage(callback.inline_message_id)
    chat_id = int(unpacked_data["chat_id"])

    if data.startswith("radioback_"):
        stations = session_data.get("last_results") or await search_radio_garden(query_text)

        text = f"🎙 **Radio Garden Search**\n\n🔍 **Pencarian:** `{query_text}`\n👇 Pilih stasiun untuk diputar:"
        buttons = []
        row = []
        for station in stations:
            prefix = "📍" if station.get("is_place", False) else "📻"
            btn = f"{prefix} {station['name']}", f"radioplay_{session_id}_{station['id']}"
            row.append(btn)
            if len(row) == 2:
                buttons.append(row)
                row = []
        if row:
            buttons.append(row)
        buttons.append([(langs("btn_close"), f"close radio_menu {session_id}")])
        markup = ikb(buttons)
        return await callback.edit_message_text(text, reply_markup=markup)
    elif data.startswith("radioplay_"):
        station_id = parts[2]

        stations_info = session_data.get("last_results", [])
        station_name = "Stasiun Pilihan"
        for s in stations_info:
            if s["id"] == station_id:
                station_name = s["name"]
                break

        await callback.edit_message_text(f"📡 Menghubungkan ke {station_name}...")
        await asyncio.sleep(3)

        try:
            pytgcalls = ubot_client.group_call
            stream_url = f"https://radio.garden/api/ara/content/listen/{station_id}/channel.mp3"

            stream = MediaStream(
                media_path=stream_url, audio_parameters=AudioQuality.STUDIO, video_flags=MediaStream.Flags.IGNORE
            )
            await pytgcalls.play(chat_id, stream)

            text_playing = f"""
**🎶 Radio Garden Aktif**

**🆔 ID Stasiun:** `{station_id}`
**📻 Nama Stasiun:** `{station_name}`
**🔍 Pencarian:** `{query_text}`
**📡 Status: Streaming... 🛰**
"""
            buttons = [[(langs("btn_back"), f"radioback_{session_id}")]]
            markup = ikb(buttons)
            return await callback.edit_message_text(text_playing, reply_markup=markup)

        except Exception as e:
            return await callback.edit_message_text(
                f"❌ **Gagal memutar radio:**\n`{e}`",
                reply_markup=ikb([[(langs("btn_back"), f"radioback_{session_id}")]]),
            )
