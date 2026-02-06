from src.command import webdl_cmd
from src.helpers import mycmd

IS_PRO = True

__MODULE_ID__ = "webdl"


@mycmd("webdl", scope="navy")
async def _(client, message, langs):
    return await webdl_cmd(client, message, langs)
