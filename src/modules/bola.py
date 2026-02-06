from src.command import bola_cmd
from src.helpers import mycmd

__MODULE_ID__ = "bola"

IS_BASIC = True


@mycmd("bola", scope="navy")
async def _(client, message, langs):
    return await bola_cmd(client, message, langs)
