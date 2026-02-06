from src.command import donghua_cmd
from src.helpers import mycmd

IS_PRO = True

__MODULE_ID__ = "donghua"


@mycmd("donghua", scope="navy")
async def _(client, message, langs):
    return await donghua_cmd(client, message, langs)
