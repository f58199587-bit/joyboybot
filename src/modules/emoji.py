from src.command import setemoji_cmd
from src.helpers import mycmd

__MODULE_ID__ = "emoji"


@mycmd(["setemoji", "getemoji"], scope="navy")
async def _(client, message, langs):
    return await setemoji_cmd(client, message, langs)
