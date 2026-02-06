"""
Original Code By Nor Sodikin
"""

import asyncio
import os
import time
import traceback
from datetime import datetime

from src.config import DEFAULT_PREFIXES, ctx, ubot_prefixes
from src.logs import logger

RECORDINGS_DIR = ".cache/recordings/"
if not os.path.exists(RECORDINGS_DIR):
    os.makedirs(RECORDINGS_DIR, exist_ok=True)


async def start_recording(client, message, langs):
    from pytgcalls.exceptions import NoActiveGroupCall
    from pytgcalls.types.stream import AudioQuality, RecordStream

    chat_id = message.chat.id

    if ctx.state.get(chat_id, "record_data"):
        return await message.edit_or_reply(
            langs("recording_is_aktif").format(client.gagal),
        )
    args = message.command
    if len(args) < 3:
        filename = f"record_{chat_id}_{int(time.time())}"
    else:
        filename = "_".join(args[2:])

    status_msg = await message.edit_or_reply(langs("proses_msg").format(client.proses))

    try:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        final_audio_file = os.path.join(RECORDINGS_DIR, f"{filename}_{timestamp}.mp3")

        await status_msg.edit(langs("recording_joined").format(client.proses))
        try:
            # Buat RecordStream dengan path file output langsung (MP3)
            record_stream = RecordStream(audio=str(final_audio_file), audio_parameters=AudioQuality.HIGH)
            # Mulai recording menggunakan record() dengan RecordStream
            await client.group_call.record(chat_id, record_stream)
            await asyncio.sleep(1)
        except NoActiveGroupCall:
            return await status_msg.edit(langs("group_call_dead").format(client.gagal))
        except Exception as e:
            logger.error(traceback.format_exc())
            return await status_msg.edit(langs("error").format(client.gagal, str(e)))

        _recordings = {
            "filename": filename,
            "audio_file": str(final_audio_file),
            "timestamp": timestamp,
            "user": message.from_user.mention if message.from_user else "Unknown",
            "client": client,
            "chat_id": chat_id,
        }
        ctx.state.set(chat_id, "record_data", _recordings)
        ctx.state.set(chat_id, "record_time", time.time())
        get_prefix = ubot_prefixes.get(client.me.id, DEFAULT_PREFIXES)
        return await status_msg.edit(
            langs("recording_started").format(
                filename,
                timestamp,
                message.from_user.mention if message.from_user else "Unknown",
                datetime.now().strftime("%H:%M:%S"),
                get_prefix[0],
            )
        )

    except Exception as e:
        logger.error(traceback.format_exc())
        return await status_msg.edit(langs("error").format(client.gagal, str(e)))


async def stop_recording(client, message, langs):

    chat_id = message.chat.id

    if not ctx.state.get(chat_id, "record_data"):
        return await message.edit_or_reply(langs("recording_is_aktif").format(client.gagal))

    status_msg = await message.edit_or_reply(langs("recording_stopped").format(client.proses))

    try:
        recording_info = ctx.state.get(chat_id, "record_data")
        audio_file = recording_info["audio_file"]
        filename = recording_info["filename"]
        timestamp = recording_info["timestamp"]
        start_times = ctx.state.get(chat_id, "record_time")

        duration = int(time.time() - start_times)
        duration_str = f"{duration // 60}:{duration % 60:02d}"

        # Leave call untuk menghentikan recording
        try:
            await client.group_call.leave_call(chat_id)
        except Exception as e:
            logger.error(f"Error leaving call: {e}")

        ctx.state.clear(chat_id)
        await asyncio.sleep(2)

        if os.path.exists(audio_file):
            file_size = os.path.getsize(audio_file)

            # Validasi bahwa file tidak kosong (minimal 1KB)
            if file_size < 1024:
                await status_msg.edit(langs("recording_file_empty").format(client.gagal, file_size))
                logger.warning(f"Recording file is too small: {file_size} bytes")
                return

            file_size_mb = file_size / (1024 * 1024)
            fix_size = f"{file_size_mb:.2f}"
            await status_msg.edit(
                langs("recording_complete").format(
                    client.sukses, filename, timestamp, duration_str, fix_size, audio_file
                )
            )

            if file_size < 50 * 1024 * 1024:
                try:
                    await client.send_audio(
                        chat_id,
                        audio_file,
                        title=f"{filename}",
                        duration=duration,
                        caption=langs("recording_caption").format(recording_info["user"], duration_str),
                    )
                except Exception as e:
                    logger.error(f"Error sending audio file: {e}")
                    return await status_msg.edit(langs("error").format(client.gagal, str(e)))
        else:
            logger.error(f"Recording file not found: {audio_file}")
            return await status_msg.edit(langs("recording_stopped_error").format(client.warn))

    except Exception as e:
        logger.error(f"Error stopping recording: {e}")
        return await status_msg.edit(langs("error").format(client.gagal, str(e)))


async def list_recordings(client, message, langs):
    try:
        recordings = list(RECORDINGS_DIR.glob("*.mp3")) + list(RECORDINGS_DIR.glob("*.mp4"))
        if not recordings:
            return await message.edit_or_reply(langs("recording_no_files"))
        recordings.sort(key=lambda x: x.stat().st_mtime, reverse=True)

        text = langs("recording_file_list")
        for i, rec_file in enumerate(recordings[:15], 1):
            file_size = rec_file.stat().st_size / (1024 * 1024)
            file_time = datetime.fromtimestamp(rec_file.stat().st_mtime).strftime("%Y-%m-%d %H:%M")

            text += f"{i}. **{rec_file.name}**\n"
            text += f"   └ 💾 {file_size:.2f} MB | 📅 {file_time}\n"

        if len(recordings) > 15:
            text += f"__... & {len(recordings) -15} __"
        return await message.edit_or_reply(text)

    except Exception as e:
        logger.error(f"Error listing recordings: {e}")
        return await message.edit_or_reply(langs("error").format(str(e)))


async def recording_status(client, message, langs):

    chat_id = message.chat.id

    if not ctx.state.get(chat_id, "record_data"):
        return await message.edit_or_reply(langs("recording_no_aktif").format(client.warn))

    recording_info = ctx.state.get(chat_id, "record_data")
    start_times = ctx.state.get(chat_id, "record_time")
    duration = int(time.time() - start_times)
    duration_str = f"{duration // 60}:{duration % 60:02d}"

    return await message.edit_or_reply(
        langs("recording_status").format(
            recording_info["filename"],
            recording_info["timestamp"],
            recording_info["user"],
            duration_str,
            recording_info["audio_file"],
        ),
    )
