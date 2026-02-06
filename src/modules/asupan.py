from src.command import asupan_cmd, cewe_cmd, cowo_cmd, pap_cmd, ppcp_cmd
from src.helpers import mycmd

__MODULE_ID__ = "asupan"

IS_BASIC = True


@mycmd("asupan", scope="navy")
async def _(client, message, langs):
    return await asupan_cmd(client, message, langs)


@mycmd("cewek", scope="navy")
async def _(client, message, langs):
    return await cewe_cmd(client, message, langs)


@mycmd("cowok", scope="navy")
async def _(client, message, langs):
    return await cowo_cmd(client, message, langs)


@mycmd("pap", scope="navy")
async def _(client, message, langs):
    return await pap_cmd(client, message, langs)


@mycmd("ppcp", scope="navy")
async def _(client, message, langs):
    return await ppcp_cmd(client, message, langs)
