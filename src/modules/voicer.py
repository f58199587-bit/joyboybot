from src.command import stt_cmd, tts_cmd, vremover_cmd
from src.helpers import mycmd

__MODULE_ID__ = "voice"


IS_BASIC = True


@mycmd("vremover", scope="navy")
async def _(client, message, langs):
    return await vremover_cmd(client, message, langs)


@mycmd("tts", scope="navy")
async def _(client, message, langs):
    return await tts_cmd(client, message, langs)


@mycmd("stt", scope="navy")
async def _(client, message, langs):
    return await stt_cmd(client, message, langs)
