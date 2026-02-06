from src.command import cekmem_vipcmd, getvip_cmd
from src.helpers import mycmd

__MODULE_ID__ = "vip"
IS_BASIC = True


@mycmd("getvip", private=True, scope="navy")
async def _(client, message, langs):
    return await getvip_cmd(client, message, langs)


@mycmd("cekmemvip", private=True, scope="navy")
async def _(client, message, langs):
    return await cekmem_vipcmd(client, message, langs)
