from src.command import dalle_cmd
from src.helpers import mycmd

__MODULE_ID__ = "dalle"


IS_PRO = True


@mycmd("dalle", scope="navy")
async def _(client, message, langs):
    return await dalle_cmd(client, message, langs)
