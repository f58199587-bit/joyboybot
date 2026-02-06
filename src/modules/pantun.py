from src.command import pantun_cmd
from src.helpers import mycmd

IS_PRO = True

__MODULE_ID__ = "pantun"


@mycmd(["pantun", "tebakan", "lelucon", "puisi", "quotes"], scope="navy")
async def _(client, message, langs):
    return await pantun_cmd(client, message, langs)
