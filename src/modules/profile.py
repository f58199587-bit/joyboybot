from src.command import (
    adminlist_cmd,
    block_cmd,
    remuname_cmd,
    setbio_cmd,
    setname_cmd,
    setonline_cmd,
    setpp_cmd,
    setuname_cmd,
    unblock_cmd,
)
from src.helpers import mycmd

__MODULE_ID__ = "profile"


IS_BASIC = True


@mycmd("setonline", scope="navy")
async def _(client, message, langs):
    return await setonline_cmd(client, message, langs)


@mycmd("unblock", scope="navy")
async def _(client, message, langs):
    return await unblock_cmd(client, message, langs)


@mycmd("block", scope="navy")
async def _(client, message, langs):
    return await block_cmd(client, message, langs)


@mycmd("setname", fakedevcmd=True, scope="navy")
async def _(client, message, langs):
    return await setname_cmd(client, message, langs)


@mycmd("setuname", fakedevcmd=True, scope="navy")
async def _(client, message, langs):
    return await setuname_cmd(client, message, langs)


@mycmd("remuname", fakedevcmd=True, scope="navy")
async def _(client, message, langs):
    return await remuname_cmd(client, message, langs)


@mycmd("setbio", fakedevcmd=True, scope="navy")
async def _(client, message, langs):
    return await setbio_cmd(client, message, langs)


@mycmd("adminlist", scope="navy")
async def _(client, message, langs):
    return await adminlist_cmd(client, message, langs)


@mycmd("setpp", fakedevcmd=True, scope="navy")
async def _(client, message, langs):
    return await setpp_cmd(client, message, langs)
