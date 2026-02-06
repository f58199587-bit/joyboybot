from src.command import (
    add_text_vid_cmd,
    splitvd_cmd,
    trim_video_cmd,
    video_speed_cmd,
    vidgif_cmd,
    vidstick_cmd,
)
from src.helpers import mycmd

__MODULE_ID__ = "video"


@mycmd(["vidsplit", "vidstick", "vidgif", "vidtext", "vidtrim", "vidspeed"], scope="navy")
async def _(client, message, langs):
    command = message.command[0]
    if command == "vidsplit":
        return await splitvd_cmd(client, message, langs)
    elif command == "vidstick":
        return await vidstick_cmd(client, message, langs)
    elif command == "vidgif":
        return await vidgif_cmd(client, message, langs)
    elif command == "vidtext":
        return await add_text_vid_cmd(client, message, langs)
    elif command == "vidtrim":
        return await trim_video_cmd(client, message, langs)
    elif command == "vidspeed":
        return await video_speed_cmd(client, message, langs)
