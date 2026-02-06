from src.command import textgen_cmd
from src.helpers import mycmd

__MODULE_ID__ = "textgen"

IS_PRO = True


@mycmd("textgen", scope="navy")
async def _(client, message, langs):
    return await textgen_cmd(client, message, langs)
