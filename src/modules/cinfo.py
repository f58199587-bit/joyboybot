from src.command import cardinfo_cmd
from src.helpers import mycmd

__MODULE_ID__ = "cardinfo"


IS_PRO = True


@mycmd(["pcard", "pcard2"], scope="navy")
async def _(client, message, langs):
    return await cardinfo_cmd(client, message, langs)
