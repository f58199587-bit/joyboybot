from src.command import font_cmd
from src.helpers import mycmd

__MODULE_ID__ = "fonts"


@mycmd("font", scope="navy")
async def _(client, message, langs):
    return await font_cmd(client, message, langs)
