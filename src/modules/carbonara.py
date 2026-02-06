from src.command import carbon_cmd
from src.helpers import mycmd

IS_PRO = True

__MODULE_ID__ = "carbon"


@mycmd(["carbon", "carbonara"], scope="navy")
async def _(client, message, langs):
    return await carbon_cmd(client, message, langs)
