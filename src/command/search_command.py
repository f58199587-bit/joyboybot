import io
import os
import random
from uuid import uuid4

import aiofiles
from bs4 import BeautifulSoup
from geopy.geocoders import Nominatim
from pyrogram.errors import MessageTooLong

from src.config import API_BOTCAHX, API_GENAI, API_MAELYN, ctx
from src.helpers import HTML, OCR, ButtonUtils, Tools, animate_proses

MAX_MEDIA_PER_BATCH = 7
MAX_CAPTION_LENGTH = 700

RANDOM_PANTUN = [
    "Percintaan",
    "Bijak",
    "Masa Depan",
    "Motivasi",
    "Jenaka",
    "Nasihat",
    "Agama",
    "Random",
]

DEFAULT_CERPEN_IMAGE = "https://files.catbox.moe/hnjkpt.jpg"

CERITA_TYPES = {
    "cerpenremaja": "remaja",
    "cerpenanak": "anak",
    "cerpenmisteri": "misteri",
    "cerpenbudaya": "budaya",
    "cerpenromantis": "romantis",
    "cerpengalau": "galau",
    "cerpengokil": "gokil",
    "cerpeninspiratif": "inspiratif",
    "cerpenkehidupan": "kehidupan",
    "cerpensastra": "sastra",
    "cerpenjepang": "jepang",
    "cerpenkorea": "korea",
    "cerpenkeluarga": "keluarga",
    "cerpenpersahabatan": "persahabatan",
    "cerpenkristen": "kristen",
    "cerpenramadhan": "ramadhan",
    "cerpenliburan": "liburan",
    "cerpenlingkungan": "lingkungan",
    "cerpenmengharukan": "mengharukan",
}


def split_message(text, length=824):
    return [text[i : i + length] for i in range(0, len(text), length)]


async def alkitab_cmd(client, message, langs):

    proses = await animate_proses(message, client.proses, langs)
    prompt = client.get_text(message)
    if not prompt:
        return await proses.edit(langs("give_prompt").format(client.gagal))

    url = f"https://alkitab.me/search?q={prompt}"
    response = await Tools.fetch.get(url)
    if response.status_code != 200:
        return await proses.edit(langs("error_status").format(client.gagal, response.status_code))

    soup = BeautifulSoup(response.text, "html.parser")
    result = []

    try:
        for div in soup.find_all("div", class_="vw"):
            a_tag = div.find("a")
            p_tag = div.find("p")

            if not a_tag or not p_tag:
                continue

            link = a_tag.get("href", "#")
            title = a_tag.get_text(strip=True)
            teks = p_tag.get_text(strip=True)

            result.append({"teks": teks, "link": link, "title": title})

        if not result:
            return await proses.edit(langs("alkitab_word_notfound").format(client.gagal, prompt))

        msg = "\n\n────────\n\n".join(f"{v['title']} - https://alkitab.me{v['link']}\n{v['teks']}" for v in result)

        if len(msg) < 4000:
            return await proses.edit(
                langs("alkitab_word_found").format(client.sukses, msg),
                disable_web_page_preview=True,
            )

        output = io.BytesIO(msg.encode("utf-8"))
        output.name = f"alkitab_{prompt}.txt"
        await client.send_document(
            message.chat.id,
            output,
        )
        return await proses.delete()

    except Exception as e:
        return await proses.edit(langs("error").format(client.gagal, str(e)))


async def pantun_cmd(client, message, langs):

    cmd = message.command[0].lower()
    input_ = client.get_text(message).lower()

    if not input_:
        input_ = random.choice(RANDOM_PANTUN).lower()

    pros = await message.edit_or_reply(langs("proses_msg").format(client.proses))
    prompt = f"{cmd} {input_}"
    params = {"q": prompt}
    headers = {"mg-apikey": API_MAELYN}
    r = await Tools.fetch.get("https://api.maelyn.sbs/api/gemini/chat", headers=headers, params=params)
    if r.status_code != 200:
        return await pros.edit(langs("error_status").format(client.gagal, r.status_code))
    data = r.json()
    return await pros.edit(data.get("result"))


async def gen_kdm(text):
    messages = [
        {
            "role": "system",
            "content": "kamu adalah seorang paranormal dari seluruh dunia dan kamu hanya menggunakan bahasa Indonesia",
        },
        {
            "role": "assistant",
            "content": (
                "Anda adalah seorang paranormal yang mampu mendeskripsikan khodam seseorang yang berupa binatang. "
                "Tugas Anda adalah mendeskripsikan khodam yang mungkin ada, termasuk wujud, sifat, dan energi yang dipancarkan. "
                "Sehingga apapun inputnya anggap itu adalah sebuah nama seseorang. Deskripsi tidak harus positif bisa saja negatif tidak masalah "
                "karena ini hiburan. Ini hanya untuk entertainment jadi bebaskan dirimu untuk menjadi seorang paranormal pada umumnya. "
                "Deskripsikan Khodam dengan singkat namun jelas, dan pastikan deskripsi tidak lebih dari 700 karakter alfabet dalam plain text "
                "serta berbahasa Indonesia."
            ),
        },
        {"role": "user", "content": HTML.clean_text(text)},
    ]
    payload = {"message": messages, "apikey": API_BOTCAHX}
    response = await Tools.fetch.post("https://api.botcahx.eu.org/api/search/openai-custom", json=payload)
    return response.json()


async def khodam_cmd(client, message, langs):

    nama = client.get_name(message)
    if not nama:
        return await message.edit_or_reply(langs("give_prompt").format(client.gagal))
    pros = await animate_proses(message, client.proses, langs)
    try:
        khodam_result = await gen_kdm(nama)
        if not khodam_result.get("result"):
            return await pros.edit(langs("error_status").format(client.gagal, khodam_result))
        params = {"prompt": HTML.clean_text(khodam_result.get("result"))}
        headers = {"mg-apikey": API_MAELYN}
        r_images = await Tools.fetch.get(
            "https://api.maelyn.sbs/api/blackbox/imagine",
            headers=headers,
            params=params,
        )
        teks = langs("khodam_result").format(
            client.sukses, nama, khodam_result.get("result"), client.profil, client.me.mention
        )
        if r_images.status_code != 200:
            await message.edit_or_reply(teks)
            return await pros.delete()
        data = r_images.json()
        images = data["result"]["url"]
        await client.send_photo(
            message.chat.id,
            photo=images,
            reply_to_message_id=message.id,
            caption=teks,
        )
        return await pros.delete()

    except Exception as er:
        return await pros.edit(langs("error").format(client.gagal, str(er)))


async def chord_cmd(client, message, langs):

    proses = await animate_proses(message, client.proses, langs)
    prompt = client.get_text(message)
    if not prompt:
        return await proses.edit(langs("give_prompt").format(client.gagal))
    arg = client.get_text(message)
    payload = {"search": arg}
    url = "https://api.siputzx.my.id/api/s/gitagram"
    respon = await Tools.fetch.post(url, json=payload)
    if respon.status_code != 200:
        return await proses.edit(langs(client.gagal, respon.status_code))
    data = respon.json()["data"]
    uniq = f"{str(uuid4())}"
    ctx.state.set(uniq.split("-")[0], "chord", data)
    inline = await ButtonUtils.send_inline_bot_result(
        message,
        message.chat.id,
        ctx.bot.me.username,
        f"inline_chord {uniq.split('-')[0]}",
    )
    if inline:
        return await proses.delete()
    return await proses.edit(langs(client.gagal, respon.status_code))


async def kbbi_cmd(client, message, langs):

    proses = await animate_proses(message, client.proses, langs)
    prompt = client.get_text(message)
    if not prompt:
        return await proses.edit(langs("give_prompt").format(client.gagal))

    url = f"https://api.maelyn.sbs/api/kbbi?q={prompt}&apikey={API_MAELYN}"
    response = await Tools.fetch.get(url)
    if response.status_code == 200:
        data = response.json()["result"]
        result = langs("kbbi_result")

        if "description" in data:
            result += langs("kbbi_desc")
            result += f"- {data.get('description')}\n\n"

        if "relatedWords" in data:
            result += langs("kbbi_other_word")
            result += ", ".join(data.get("relatedWords")) + "\n\n"

        if "baseWord" in data:
            result += langs("kbbi_base")
            result += f"- **{data['baseWord']}\n"
        try:
            return await proses.edit(result)
        except MessageTooLong:
            with io.BytesIO(str.encode(str(result))) as out_file:
                out_file.name = f"{prompt}.txt"
                await message.reply_document(document=out_file)
            return await proses.delete()
    else:
        return await proses.edit(langs("error_status").format(client.gagal, response.status_code))


async def ocr_cmd(client, message, langs):

    reply = message.reply_to_message
    if not reply or not reply.photo and not reply.sticker:
        return await message.reply_text(langs("reply_photo").format(client.gagal))

    proses = await animate_proses(message, client.proses, langs)
    try:
        media_path = await reply.download(in_memory=True)
        gemini_ocr = OCR(API_GENAI)
        result = await gemini_ocr.read_text(media_path.getvalue())
        return await proses.edit(f"{client.sukses}<code>{result}</code>")
    except Exception as e:
        return await proses.edit(langs("error").format(client.gagal, str(e)))


async def pastebin_cmd(client, message, langs):

    proses = await animate_proses(message, client.proses, langs)
    if not message.reply_to_message:
        return await proses.edit(langs("reply_needed").format(client.gagal))
    r = message.reply_to_message
    if not r.text and not r.document:
        return await proses.edit(langs("reply_document").format(client.gagal))
    if r.text:
        content = str(r.text)
    else:
        if r.document.file_size > 40000:
            return await proses.edit(langs("error_status").format(client.gagal, r.document.file_size))
        doc = await message.reply_to_message.download()
        async with aiofiles.open(doc, mode="r") as f:
            content = await f.read()
        os.remove(doc)
    link = await Tools.paste(content)
    try:
        return await proses.edit(langs("pastebin").format(client.sukses, link))
    except Exception as er:
        return await proses.edit(langs("error").format(client.gagal, str(er)))


async def infoanime_cmd(client, message, langs):

    proses = await animate_proses(message, client.proses, langs)
    url = "https://api.siputzx.my.id/api/anime/samehadaku/latest"
    response = await Tools.fetch.post(url)
    if response.status_code != 200:
        return await proses.edit(langs("error_status").format(client.gagal, response.status_code))
    data = response.json()["data"]
    uniq = f"{str(uuid4())}"
    ctx.state.set(uniq.split("-")[0], "anime", data)
    inline = await ButtonUtils.send_inline_bot_result(
        message,
        message.chat.id,
        ctx.bot.me.username,
        f"inline_anime {uniq.split('-')[0]}",
    )
    if inline:
        return await proses.delete()
    return await proses.edit(langs("error_status").format(client.gagal, response.status_code))


async def artiname_cmd(client, message, langs):

    proses = await animate_proses(message, client.proses, langs)
    if message.reply_to_message:
        if message.reply_to_message.sender_chat:
            nama = message.reply_to_message.sender_chat.title
        elif message.reply_to_message.from_user:
            nama = message.reply_to_message.from_user.first_name
            if message.reply_to_message.from_user.last_name:
                nama = f"{message.reply_to_message.from_user.first_name} {message.reply_to_message.from_user.last_name or ''}"
        else:
            return await proses.edit(langs("need_meet").format(client.gagal))
    else:
        if len(message.command) < 2:
            return await proses.edit(langs("valid_user").format(client.gagal))
        try:
            nama = message.text.split()[1]
        except IndexError:
            return await proses.edit(langs("need_meet").format((client.gagal)))

    url = f"https://api.siputzx.my.id/api/primbon/artinama?nama={nama}"
    rp = await Tools.fetch.get(url)
    if rp.status_code != 200:
        return await proses.edit(langs("error_status").format(client.gagal, rp.status_code))

    data = rp.json()
    if not data.get("status"):
        return await proses.edit(langs("error_status").format(client.gagal, rp.status_code))

    nama_res = data["data"]["nama"].title()
    arti_res = data["data"]["arti"]
    catatan_res = data["data"].get("catatan", "")

    reply_text = langs("artinama").format(nama_res, arti_res)
    if catatan_res:
        reply_text += f"<b>\n💡 <i>{catatan_res}</i></b>"

    return await proses.edit(reply_text)


async def zodiak_cmd(client, message, langs):

    proses = await animate_proses(message, client.proses, langs)
    ZODIAK_LIST = [
        "aries",
        "taurus",
        "gemini",
        "cancer",
        "leo",
        "virgo",
        "libra",
        "scorpio",
        "sagitarius",
        "capricorn",
        "aquarius",
        "pisces",
    ]
    if len(message.command) < 2:
        return await proses.edit(
            langs("zodiak_need_query").format(client.gagal, ", ".join([z.capitalize() for z in ZODIAK_LIST]))
        )
    try:
        query = message.text.split(None, 1)[1].strip().lower()
    except Exception as er:
        return await proses.edit(langs("error").format(client.gagal, str(er)))
    if query not in ZODIAK_LIST:
        return await proses.edit(
            langs("zodiak_example").format(client.gagal, ", ".join([z.capitalize() for z in ZODIAK_LIST]))
        )
    url = f"https://api.siputzx.my.id/api/primbon/zodiak?zodiak={query}"
    rp = await Tools.fetch.get(url)

    if rp.status_code != 200:
        return await proses.edit(langs("error_status").format(client.gagal, rp.status_code))

    data = rp.json()
    if not data.get("status"):
        return await proses.edit(langs("error_status").format(client.gagal, rp.status_code))

    z = data["data"]
    teks = langs("zodiak_result").format(
        z["zodiak"],
        z["nomor_keberuntungan"],
        z["aroma_keberuntungan"],
        z["planet_yang_mengitari"],
        z["bunga_keberuntungan"],
        z["warna_keberuntungan"],
        z["batu_keberuntungan"],
        z["elemen_keberuntungan"],
        z["pasangan_zodiak"],
    )
    return await proses.edit(teks)


async def tafsir_cmd(client, message, langs):

    proses = await animate_proses(message, client.proses, langs)

    prompt = client.get_text(message)
    if not prompt:
        return await proses.edit(langs("give_prompt").format(client.gagal))

    url = f"https://api.siputzx.my.id/api/primbon/tafsirmimpi?mimpi={prompt}"
    response = await Tools.fetch.get(url)
    if response.status_code != 200:
        return await proses.edit(langs("error_status").format(client.gagal, response.status_code))

    data = response.json().get("data")
    if not data:
        return await proses.edit(langs("error_status").format(client.gagal, response.status_code))

    keyword = data.get("keyword", "Tidak diketahui")
    hasil_list = data.get("hasil", [])
    total = data.get("total", "0")
    solusi = data.get("solusi", "")

    hasil_teks = ""
    if hasil_list:
        hasil_teks = "\n".join(f"• {item}" for item in hasil_list)
    else:
        hasil_teks = langs("tafsir_mimpi_noresult")

    solusi_teks = solusi.strip().replace("      ", "").replace("\n", "\n")

    teks = langs("tafsir_mimpi_result").format(keyword, total, hasil_teks, solusi_teks)
    return await proses.edit(teks)


async def maps_cmd(client, message, langs):

    proses = await animate_proses(message, client.proses, langs)
    prompt = client.get_text(message)
    if not prompt:
        return await proses.edit(langs("valid_location").format(client.gagal, message.text.split()[0]))
    try:
        geolocator = Nominatim(user_agent="User")
        geoloc = geolocator.geocode(prompt)
        if geoloc is None:
            return await proses.edit(langs("location_notfound").format(client.gagal))
        lon = geoloc.longitude
        lat = geoloc.latitude
        await message.reply_location(latitude=lat, longitude=lon)
        return await proses.delete()
    except Exception as er:
        return await proses.edit(langs("error").format(client.gagal, str(er)))
