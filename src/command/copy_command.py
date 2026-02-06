import asyncio
import traceback

from pyrogram.errors import FloodPremiumWait, FloodWait, RPCError

from src.helpers import Tools, animate_proses
from src.logs import logger


async def copyall_cmd(client, message, langs):

    args = message.command[1:]

    if len(args) < 1:
        return await message.edit_or_reply(
            langs("give_url_telegram").format(client.gagal),
        )

    proses = await animate_proses(message, client.proses, langs)
    chat_id = message.chat.id
    links_input = args[0]

    links_list = [link.strip() for link in links_input.split(",")]

    successful_copies = 0
    skipped_messages = 0
    message_thread_id = message.message_thread_id or None

    try:
        for link in links_list:
            chats, msg_id = Tools.get_link(link)
            if chats is None or msg_id is None:
                await message.edit_or_reply(langs("error_status").format(client.gagal, link))
                continue

            try:
                msg = await client.get_messages(chats, msg_id)

                if not msg:
                    skipped_messages += 1
                    await message.edit_or_reply(langs("error_status").format(client.gagal, link))
                    continue
                try:
                    await msg.copy(chat_id, message_thread_id=message_thread_id)
                    successful_copies += 1
                except (FloodWait, FloodPremiumWait) as wet:
                    await asyncio.sleep(wet.value)
                    await msg.copy(chat_id, message_thread_id=message_thread_id)
                    successful_copies += 1

                except Exception:
                    if msg.media:
                        cnt = await message.edit_or_reply(langs("download_msg").format(client.gagal, msg_id))
                        if await Tools.download_media(msg, client, cnt, message):
                            successful_copies += 1

                    else:
                        try:
                            if msg.text:
                                await client.send_message(chat_id, msg.text, message_thread_id=message_thread_id)
                                successful_copies += 1
                            else:
                                skipped_messages += 1

                        except Exception:
                            skipped_messages += 1

            except (FloodWait, FloodPremiumWait) as flood:
                await asyncio.sleep(flood.value)
                try:
                    msg = await client.get_messages(chats, msg_id)
                    if msg:
                        await msg.copy(chat_id, message_thread_id=message_thread_id)
                        successful_copies += 1
                except Exception as er:
                    skipped_messages += 1
                    await message.edit_or_reply(langs("error").format(client.gagal, str(er)))
            except RPCError as rpc_error:
                skipped_messages += 1
                await message.edit_or_reply(langs("error").format(client.gagal, str(rpc_error)))
            except Exception as er:
                logger.error(f"Error processing message {msg_id}: {traceback.format_exc()}")
                skipped_messages += 1
                await message.edit_or_reply(langs("error").format(client.gagal, str(er)))
        await proses.delete()
        return await client.send_message(
            chat_id,
            text=langs("copy_sukses").format(client.sukses, len(links_list), successful_copies, skipped_messages),
            message_thread_id=message_thread_id,
        )

    except Exception as e:
        logger.error(f"Overall process error: {traceback.format_exc()}")
        return await message.edit_or_reply(
            langs("error").format(client.gagal, str(e)), message_thread_id=message_thread_id
        )
