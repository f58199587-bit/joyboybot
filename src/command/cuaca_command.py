import traceback

import src.config as config
from src.helpers import Tools, animate_proses


async def cuaca_cmd(client, message, langs):

    prs = await animate_proses(message, client.proses, langs)

    prompt = client.get_text(message)
    if not prompt:
        return await prs.edit(langs("valid_location").format(client.gagal, message.text.split()[0]))

    headers = {"mg-apikey": config.API_MAELYN}
    params = {"q": prompt}
    url = "https://api.maelyn.sbs/api/cuaca"

    respon = await Tools.fetch.get(url, headers=headers, params=params)

    if respon.status_code != 200:
        return await prs.edit(langs("error_status").format(client.gagal, respon.status_code))

    try:
        data = respon.json().get("result", {})
        kota = data.get("city", "-")
        suhu = data.get("temperature", "-")
        angin = data.get("wind", "-")
        kelembaban = data.get("humidity", "-")
        cuaca = data.get("weather", "-")
        deskripsi = data.get("description", "-")
        tekanan = data.get("pressure", "-")
        latitude = data.get("latitude", "-")
        longitude = data.get("longitude", "-")

        short_address = f"{cuaca} — {deskripsi}, Suhu: {suhu}"

        detail_text = langs("cuaca_result").format(
            kota, latitude, longitude, suhu, kelembaban, cuaca, deskripsi, angin, tekanan
        )

        venue_msg = await message.reply_venue(
            latitude=latitude,
            longitude=longitude,
            title=str(kota),
            address=short_address[:128],
            quote=True,
        )

        return await prs.edit(detail_text, reply_to_message_id=venue_msg.id)

    except Exception as e:
        print(traceback.format_exc())
        return await prs.edit(langs("error").format(client.gagal, str(e)))
