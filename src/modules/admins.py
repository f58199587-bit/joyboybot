from src.command import (
    ban_cmd,
    del_cmd,
    group_cmd,
    kick_cmd,
    mute_cmd,
    pin_cmd,
    promote_cmd,
    purge_cmd,
    purgeme_cmd,
    report_cmd,
    staff_cmd,
    zombies_cmd,
)
from src.helpers import mycmd

__MODULE_ID__ = "admins"


@mycmd("staff", group=True, scope="navy")
async def _(client, message, langs):
    return await staff_cmd(client, message, langs)


@mycmd("purgeme", scope="navy")
async def _(client, message, langs):
    return await purgeme_cmd(client, message, langs)


@mycmd("purge", scope="navy")
async def _(client, message, langs):
    return await purge_cmd(client, message, langs)


@mycmd(["kick", "delkick"], group=True, admins=True, scope="navy")
async def _(client, message, langs):
    return await kick_cmd(client, message, langs)


@mycmd(["ban", "delban", "unban"], group=True, admins=True, scope="navy")
async def _(client, message, langs):
    return await ban_cmd(client, message, langs)


@mycmd("del", scope="navy")
async def _(client, message, langs):
    return await del_cmd(client, message, langs)


@mycmd(["pin", "unpin"], scope="navy")
async def _(client, message, langs):
    return await pin_cmd(client, message, langs)


@mycmd(["mute", "delmute", "unmute"], group=True, admins=True, scope="navy")
async def _(client, message, langs):
    return await mute_cmd(client, message, langs)


@mycmd("zombies", group=True, admins=True, scope="navy")
async def _(client, message, langs):
    return await zombies_cmd(client, message, langs)


@mycmd("report", group=True, scope="navy")
async def _(client, message, langs):
    return await report_cmd(client, message, langs)


@mycmd(["fullpromote", "promote", "demote"], group=True, admins=True, scope="navy")
async def _(client, message, langs):
    return await promote_cmd(client, message, langs)


@mycmd(["title", "group"], group=True, admins=True, scope="navy")
async def _(client, message, langs):
    return await group_cmd(client, message, langs)
