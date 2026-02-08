import asyncio
import random
from random import choice

from pyrogram import enums, types

from src.helpers import animate_proses


async def asupan_cmd(client, message, langs):

    y = await animate_proses(message, client.proses, langs)
    await asyncio.sleep(3)
    try:
        asupannya = []
        async for asupan in client.search_messages("@asupanpenyegarrr", filter=enums.MessagesFilter.VIDEO):
            asupannya.append(asupan)
        video = random.choice(asupannya)
        try:
            await video.copy(
                message.chat.id,
                caption=langs("upload_by").format(client.sukses, client.me.mention),
                reply_to_message_id=message.id,
            )
            return await y.delete()
        except Exception:
            return await y.edit(langs("cannot_send_media").format(client.gagal))
    except Exception as e:
        return await y.edit(langs("error").format(client.gagal, e))


async def cewe_cmd(client, message, langs):

    y = await animate_proses(message, client.proses, langs)
    await asyncio.sleep(3)
    try:
        ayangnya = []
        async for ayang in client.search_messages("@AyangSaiki", filter=enums.MessagesFilter.PHOTO):
            ayangnya.append(ayang)
        photo = random.choice(ayangnya)
        try:
            await photo.copy(
                message.chat.id,
                caption=langs("upload_by").format(client.sukses, client.me.mention),
                reply_to_message_id=message.id,
            )
            return await y.delete()
        except Exception:
            return await y.edit(langs("cannot_send_media").format(client.gagal))
    except Exception as error:
        return await y.edit(langs("error").format(client.gagal, error))


async def cowo_cmd(client, message, langs):

    y = await animate_proses(message, client.proses, langs)
    await asyncio.sleep(3)
    try:
        ayang2nya = []
        async for ayang2 in client.search_messages("@Ayang2Saiki", filter=enums.MessagesFilter.PHOTO):
            ayang2nya.append(ayang2)
        photo = random.choice(ayang2nya)
        try:
            await photo.copy(
                message.chat.id,
                caption=langs("upload_by").format(client.sukses, client.me.mention),
                reply_to_message_id=message.id,
            )
            return await y.delete()
        except Exception:
            await y.edit(langs("cannot_send_media").format(client.gagal))
    except Exception as error:
        return await y.edit(langs("error").format(client.gagal, error))


async def pap_cmd(client, message, langs):

    y = await animate_proses(message, client.proses, langs)
    await asyncio.sleep(3)
    try:
        await message.reply_photo(
            choice(
                [
                    lol.photo.file_id
                    async for lol in client.search_messages("@mm_kyran", filter=enums.MessagesFilter.PHOTO)
                ]
            ),
            False,
            caption=langs("upload_by").format(client.sukses, client.me.mention),
        )
        return await y.delete()
    except Exception as e:
        return await y.edit(langs("error").format(client.gagal, e))


async def ppcp_cmd(client, message, langs):

    pros = await animate_proses(message, client.proses, langs)

    url = "medialuci"
    ppcp_pairs = []

    try:
        photos = []
        async for media in client.search_messages(url, filter=enums.MessagesFilter.PHOTO):
            photos.append(media.photo.file_id)

        if len(photos) < 2:
            return await pros.delete()

        for i in range(0, len(photos) - 1, 2):
            ppcp_pairs.append([photos[i], photos[i + 1]])

        selected_pair = random.choice(ppcp_pairs)

        media_group = [types.InputMediaPhoto(photo) for photo in selected_pair]
        try:
            await client.send_media_group(
                message.chat.id,
                media=media_group,
                reply_to_message_id=message.id,
            )
            return await pros.delete()

        except Exception:
            return await pros.edit(langs("cannot_send_media").format(client.gagal))
    except Exception as error:
        return await pros.edit(langs("error").format(client.gagal, error))

