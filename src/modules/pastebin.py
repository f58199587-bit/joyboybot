from src.command import pastebin_cmd
from src.helpers import mycmd

__MODULE_ID__ = "pastebin"


@mycmd(["bin", "paste"], scope="navy")
async def _(client, message, langs):
    return await pastebin_cmd(client, message, langs)
