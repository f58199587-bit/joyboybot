from src.command import tg_cmd
from src.helpers import mycmd

__MODULE_ID__ = "graph"


IS_PRO = True


@mycmd("tg", scope="navy")
async def _(client, message, langs):
    return await tg_cmd(client, message, langs)
