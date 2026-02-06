from src.command import REP_BLOCK
from src.helpers import AFK_, mycmd

__MODULE_ID__ = "afk"


IS_BASIC = True


@mycmd._costum_cmd("REP_BLOCK", scope="navy")
async def _(client, message, langs):
    return await REP_BLOCK(client, message, langs)


@mycmd("afk", scope="navy")
async def _(client, message, langs):
    return await AFK_.set_afk(client, message, langs)


@mycmd._costum_cmd("AFK", scope="navy")
async def _(client, message, langs):
    return await AFK_.get_afk(client, message, langs)


@mycmd._costum_cmd("UNAFK", scope="navy")
async def _(client, message, langs):
    return await AFK_.unset_afk(client, message, langs)
