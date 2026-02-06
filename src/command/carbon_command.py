import io

from src.helpers import ImageManipulator, animate_proses


async def carbon_cmd(client, message, langs):

    reply = message.reply_to_message

    proses = await animate_proses(message, client.proses, langs)
    if not reply:
        return await proses.edit(langs("reply_needed").format(client.gagal))

    imageman_helper = ImageManipulator()
    try:

        text = None

        if reply.document:
            doc = reply.document
            if doc.file_name and doc.file_name.endswith((".txt", ".sh", ".py", ".js", ".json", ".md")):
                try:
                    file_io = await reply.download(in_memory=True)
                    text = file_io.getvalue()
                    if len(text) > 4096:
                        return await proses.edit(langs("max_characters").format(client.gagal))
                except Exception as e:
                    return await proses.edit(langs("error").format(client.gagal, str(e)))
            else:
                return await proses.edit(langs("unsupported_type").format(client.gagal))

        elif reply.text:
            text = reply.text

        else:
            return await proses.edit(langs("reply_needed").format(client.gagal))

        if not text or not text.strip():
            return await proses.edit(langs("reply_needed").format(client.gagal))
        try:
            user = await client.get_users(reply.from_user.id if reply.from_user else reply.sender_chat.id)

            pfp_bytes = None
            if user.photo:
                pfp_io = await client.download_media(user.photo.big_file_id, in_memory=True)
                pfp_bytes = pfp_io.getvalue()

            bahan = await imageman_helper.create_quote_carbon(text, user.first_name, pfp_bytes)
            output = io.BytesIO(bahan)
            output.name = f"{client.me.id}_carbon_quote.png"
            await proses.delete()
            return await message.reply_photo(output)
        except Exception as err:
            return await proses.edit(langs("error").format(client.gagal, str(err)))
    except Exception as error:
        return await proses.edit(langs("error").format(client.gagal, str(error)))
