from src.command import (
    bl_leave,
    cleardb_leave,
    getbl_leave,
    getmute_cmd,
    join_cmd,
    kickme_cmd,
    leave_cmd,
    unbl_leave,
)
from src.helpers import mycmd

__MODULE_ID__ = "extras"


@mycmd("getmute", fakedevcmd=True, scope="navy")
async def _(client, message, langs):
    return await getmute_cmd(client, message, langs)


@mycmd("join", fakedevcmd=True, scope="navy")
async def _(client, message, langs):
    return await join_cmd(client, message, langs)


@mycmd("kickme", scope="navy")
async def _(client, message, langs):
    return await kickme_cmd(client, message, langs)


@mycmd("leave", fakedevcmd=True, scope="navy")
async def _(client, message, langs):
    return await leave_cmd(client, message, langs)


@mycmd("bl-leave", scope="navy")
async def _(client, message, langs):
    return await bl_leave(client, message, langs)


@mycmd("unbl-leave", scope="navy")
async def _(client, message, langs):
    return await unbl_leave(client, message, langs)


@mycmd("getbl-leave", scope="navy")
async def _(client, message, langs):
    return await getbl_leave(client, message, langs)


@mycmd("cleardb-leave", scope="navy")
async def _(client, message, langs):
    return await cleardb_leave(client, message, langs)
