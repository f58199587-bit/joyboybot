from src.command import mmf_cmd
from src.helpers import mycmd

__MODULE_ID__ = "memify"


@mycmd(["mmf", "memify"], scope="navy")
async def _(client, message, langs):
    return await mmf_cmd(client, message, langs)
