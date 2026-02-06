from src.command import ADD_ME, DELETED_MESSAGES, EDITED, LOGS_GROUP, REPLY, logs_cmd
from src.helpers import mycmd

__MODULE_ID__ = "logs"


@mycmd("logs", scope="navy")
async def _(client, message, langs):
    return await logs_cmd(client, message, langs)


@mycmd._costum_cmd("LOGS_GROUP", scope="navy")
async def _(client, message, langs):
    return await LOGS_GROUP(client, message, langs)


@mycmd._costum_cmd("REPLY", scope="navy")
@mycmd._is_log
async def _(client, message, langs):
    return await REPLY(client, message, langs)


@mycmd(is_edited=True, scope="navy")
async def _(client, message, langs):
    return await EDITED(client, message, langs)


@mycmd._costum_cmd("ADD_ME", scope="navy")
async def _(client, message, langs):
    return await ADD_ME(client, message, langs)


@mycmd(is_deleted=True, scope="navy")
async def _(client, messages, langs):
    return await DELETED_MESSAGES(client, messages, langs)
