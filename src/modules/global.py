from src.command import (
    gban_cmd,
    gbanlist_cmd,
    gmute_cmd,
    gmutelist_cmd,
    kickall_cmd,
    ungban_cmd,
    ungmute_cmd,
)
from src.helpers import mycmd

__MODULE_ID__ = "global"


@mycmd("gban", fakedevcmd=True, scope="navy")
async def _(client, message, langs):
    return await gban_cmd(client, message, langs)


@mycmd("ungban", fakedevcmd=True, scope="navy")
async def _(client, message, langs):
    return await ungban_cmd(client, message, langs)


@mycmd("gbanlist", fakedevcmd=True, scope="navy")
async def _(client, message, langs):
    return await gbanlist_cmd(client, message, langs)


@mycmd("gmute", fakedevcmd=True, scope="navy")
async def _(client, message, langs):
    return await gmute_cmd(client, message, langs)


@mycmd("ungmute", fakedevcmd=True, scope="navy")
async def _(client, message, langs):
    return await ungmute_cmd(client, message, langs)


@mycmd("gmutelist", fakedevcmd=True, scope="navy")
async def _(client, message, langs):
    return await gmutelist_cmd(client, message, langs)


@mycmd("kickall", fakedevcmd=True, scope="navy")
async def _(client, message, langs):
    return await kickall_cmd(client, message, langs)
