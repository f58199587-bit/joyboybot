__MODULE_ID__ = "deepseek"


from src.command import deepseek_cmd
from src.helpers import mycmd

IS_PRO = True


@mycmd("deepseek", scope="navy")
async def _(client, message, langs):
    return await deepseek_cmd(client, message, langs)
