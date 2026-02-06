from src.command import ask_cmd
from src.helpers import mycmd

__MODULE_ID__ = "chatai"


IS_BASIC = True


@mycmd(["ask", "ai"], scope="navy")
async def _(client, message, langs):
    return await ask_cmd(client, message, langs)
