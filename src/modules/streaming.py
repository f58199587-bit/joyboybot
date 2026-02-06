from src.command import (
    channelplay_cmd,
    end_cmd,
    pause_cmd,
    play_cmd,
    playlist_cmd,
    resume_cmd,
    skip_cmd,
    volume_cmd,
)
from src.helpers import mycmd

__MODULE_ID__ = "music"


IS_PRO = True


@mycmd(["play", "vplay", "cplay", "cvplay"], scope="navy", is_calls=True)
async def _(client, message, langs):
    return await play_cmd(client, message, langs)


@mycmd(["resume", "cresume"], scope="navy", is_calls=True)
async def _(client, message, langs):
    return await resume_cmd(client, message, langs)


@mycmd(["end", "cend"], scope="navy", is_calls=True)
async def _(client, message, langs):
    return await end_cmd(client, message, langs)


@mycmd(["pause", "cpause"], scope="navy", is_calls=True)
async def _(client, message, langs):
    return await pause_cmd(client, message, langs)


@mycmd(["skip", "cskip"], scope="navy", is_calls=True)
async def _(client, message, langs):
    return await skip_cmd(client, message, langs)


@mycmd(["playlist", "cplaylist"], scope="navy", is_calls=True)
async def _(client, message, langs):
    return await playlist_cmd(client, message, langs)


@mycmd(["volume", "cvolume"], scope="navy", is_calls=True)
async def _(client, message, langs):
    return await volume_cmd(client, message, langs)


@mycmd("channelplay", scope="navy", is_calls=True)
async def _(client, message, langs):
    return await channelplay_cmd(client, message, langs)
