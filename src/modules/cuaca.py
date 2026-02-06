from src.command import cuaca_cmd
from src.helpers import mycmd

__MODULE_ID__ = "cuaca"

IS_BASIC = True


@mycmd("cuaca", scope="navy")
async def _(client, message, langs):
    return await cuaca_cmd(client, message, langs)
