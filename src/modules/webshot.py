from src.command import webss_cmd
from src.helpers import mycmd

IS_PRO = True

__MODULE_ID__ = "webshot"


@mycmd("webss", scope="navy")
async def _(client, message, langs):
    return await webss_cmd(client, message, langs)
