from src.command import genai_cmd
from src.helpers import mycmd

__MODULE_ID__ = "genai"


IS_PRO = True


@mycmd("genai", scope="navy")
async def _(client, message, langs):
    return await genai_cmd(client, message, langs)
