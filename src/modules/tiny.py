from src.command import tiny_cmd
from src.helpers import mycmd

IS_PRO = True

__MODULE_ID__ = "tiny"


@mycmd("tiny", scope="navy")
async def _(client, message, langs):
    return await tiny_cmd(client, message, langs)
