from src.command import AUTO_APPROVE, PMPERMIT, nopm_cmd, okpm_cmd, pmpermit_cmd
from src.helpers import mycmd

__MODULE_ID__ = "pmpermit"


@mycmd("pmpermit", fakedevcmd=True, scope="navy")
async def _(client, message, langs):
    return await pmpermit_cmd(client, message, langs)


@mycmd("ok", private=True, scope="navy")
async def _(client, message, langs):
    return await okpm_cmd(client, message, langs)


@mycmd("no", private=True, scope="navy")
async def _(client, message, langs):
    return await nopm_cmd(client, message, langs)


@mycmd._costum_cmd("PMPERMIT", scope="navy")
async def _(client, message, langs):
    return await PMPERMIT(client, message, langs)


@mycmd._costum_cmd("AUTO_APPROVE", scope="navy")
async def _(client, message, langs):
    return await AUTO_APPROVE(client, message, langs)
