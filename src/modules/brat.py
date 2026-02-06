from src.command import brat_cmd
from src.helpers import mycmd

__MODULE_ID__ = "brat"


@mycmd(["brat", "vbrat"], scope="navy")
async def _(client, message, langs):
    return await brat_cmd(client, message, langs)
