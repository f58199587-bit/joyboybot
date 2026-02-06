from src.command import gemini_cmd
from src.helpers import mycmd

__MODULE_ID__ = "gemini"


IS_PRO = True


@mycmd("gemini", scope="navy")
async def _(client, message, langs):
    return await gemini_cmd(client, message, langs)
