from src.command import help_cmd
from src.helpers import mycmd

__MODULE_ID__ = "help"


@mycmd("help", fakedevcmd=True, scope="navy")
async def _(client, message, langs):
    return await help_cmd(client, message, langs)
