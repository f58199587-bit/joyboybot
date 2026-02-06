from src.command import kbbi_cmd
from src.helpers import mycmd

__MODULE_ID__ = "kbbi"


IS_PRO = True


@mycmd("kbbi", scope="navy")
async def _(client, message, langs):
    return await kbbi_cmd(client, message, langs)
