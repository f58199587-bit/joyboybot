from src.command import kalkulator_cmd
from src.helpers import mycmd

__MODULE_ID__ = "calculator"


IS_BASIC = True


@mycmd(["calc", "kalkulator"], scope="navy")
async def _(client, message, langs):
    return await kalkulator_cmd(client, message, langs)
