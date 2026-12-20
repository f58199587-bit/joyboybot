from src.command import addpack_cmd, kang_cmd, unkang_cmd
from src.helpers import mycmd

__MODULE_ID__ = "sticker"


@mycmd("unkang", scope="navy")
async def _(client, message, langs):
    return await unkang_cmd(client, message, langs)


@mycmd("kang", scope="navy")
async def _(client, message, langs):
    return await kang_cmd(client, message, langs)


@mycmd("addpack", scope="navy")
async def _(client, message, langs):
    return await addpack_cmd(client, message, langs)
