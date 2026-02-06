from src.command import inline_cmd
from src.helpers import mycmd

__MODULE_ID__ = "alive"


@mycmd("alive", scope="navy")
async def _(client, message, langs):
    return await inline_cmd(client, message, langs)
