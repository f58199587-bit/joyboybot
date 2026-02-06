from src.command import (
    addbcdb_cmd,
    addbl_cmd,
    bc_cmd,
    bcerror_cmd,
    cancel_cmd,
    delbcdb_cmd,
    delbl_cmd,
    gcast_cmd,
    listbcdb_cmd,
    listbl_cmd,
    sendinline_cmd,
    ucast_cmd,
)
from src.helpers import mycmd

__MODULE_ID__ = "broadcast"


@mycmd("bc", fakedevcmd=True, scope="navy")
async def _(client, message, langs):
    return await bc_cmd(client, message, langs)


@mycmd("gcast", fakedevcmd=True, scope="navy")
async def _(client, message, langs):
    return await gcast_cmd(client, message, langs)


@mycmd("ucast", fakedevcmd=True, scope="navy")
async def _(client, message, langs):
    return await ucast_cmd(client, message, langs)


@mycmd("bc-error", fakedevcmd=True, scope="navy")
async def _(client, message, langs):
    return await bcerror_cmd(client, message, langs)


@mycmd("cancel", fakedevcmd=True, scope="navy")
async def _(client, message, langs):
    return await cancel_cmd(client, message, langs)


@mycmd("addbl", multicmd=True, scope="navy")
async def _(client, message, langs):
    return await addbl_cmd(client, message, langs)


@mycmd("delbl", multicmd=True, scope="navy")
async def _(client, message, langs):
    return await delbl_cmd(client, message, langs)


@mycmd("listbl", multicmd=True, scope="navy")
async def _(client, message, langs):
    return await listbl_cmd(client, message, langs)


@mycmd("add-bcdb", scope="navy")
async def _(client, message, langs):
    return await addbcdb_cmd(client, message, langs)


@mycmd("del-bcdb", scope="navy")
async def _(client, message, langs):
    return await delbcdb_cmd(client, message, langs)


@mycmd("list-bcdb", scope="navy")
async def _(client, message, langs):
    return await listbcdb_cmd(client, message, langs)


@mycmd("send", scope="navy")
async def _(client, message, langs):
    return await sendinline_cmd(client, message, langs)
