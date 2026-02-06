from src.command import autobc_cmd
from src.helpers import mycmd

__MODULE_ID__ = "autobc"
IS_BASIC = True


@mycmd("autobc", fakedevcmd=True, scope="navy")
async def _(client, message, langs):
    return await autobc_cmd(client, message, langs)
